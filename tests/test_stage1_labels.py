"""Stage 1 coding scheme, label storage, review queues and the coding tab, on synthetic data."""

import json
import tkinter as tk
import unittest
from tkinter import ttk
from unittest.mock import patch

import app
import blocks
import stage1_labels as labels

from .test_blocks import Project


def complete(**change):
    values = dict(
        labels.blank(), speaker='FAN', register='CDS', addressee='child', boundary='B0', confidentiality='non_sensitive'
    )
    values.update(change)
    return values


class SchemeTests(unittest.TestCase):
    def test_problems_name_each_missing_item(self):
        self.assertEqual(
            labels.problems(labels.blank(), 'training'), ['speaker', 'register', 'boundary code', 'confidentiality']
        )
        self.assertEqual(
            labels.problems(complete(addressee=''), 'GS'), ['addressee (required for gold-standard blocks)']
        )
        self.assertEqual(labels.problems(complete(addressee=''), 'training'), [])
        self.assertEqual(labels.problems(complete(speaker='OTHER'), 'training'), ['speaker OTHER reason'])
        self.assertEqual(labels.problems(complete(register='OTHER', register_other_reason='tv_media'), 'training'), [])
        self.assertEqual(labels.problems(complete(boundary='B1'), 'training'), ['a boundary reason for B1'])
        self.assertEqual(
            labels.problems(complete(boundary='B2', boundary_reasons=['noise', 'oops']), 'training'),
            ['boundary reasons'],
        )

    def test_unknown_is_a_valid_judgement_and_old_labels_are_read_as_new(self):
        self.assertEqual(
            labels.problems(complete(speaker='UNKNOWN', register='UNKNOWN', addressee='unknown'), 'GS'), []
        )
        self.assertNotIn('JUNK', labels.SPEAKER + labels.REGISTER)
        old = labels.normalize(
            dict(speaker='JUNK', speaker_junk_reason='tv_media', register='CDS', addressee='unclear')
        )
        self.assertEqual(
            (old['speaker'], old['speaker_other_reason'], old['addressee']), ('OTHER', 'tv_media', 'unknown')
        )
        self.assertNotIn('speaker_junk_reason', old)
        share = labels.unknown_share(
            [complete(), complete(register='UNKNOWN'), complete(addressee='unknown'), complete()]
        )
        self.assertEqual((share['unknown_any'], share['unknown_any_share'], share['unknown_register']), (2, 0.5, 1))

    def test_clean_and_three_code_view(self):
        value = labels.clean(complete(speaker_other_reason='tv_media', boundary_reasons=['noise'], notes='  ok '))
        self.assertEqual((value['speaker_other_reason'], value['boundary_reasons'], value['notes']), ('', [], 'ok'))
        self.assertEqual([labels.three_code(b) for b in labels.BOUNDARY], ['B0', 'B1', 'B2', 'B2'])


class StorageTests(Project):
    def setUp(self):
        super().setUp()
        blocks.build_index(self.project)
        self.settings, _, self.rows = blocks.load_index(self.project)
        self.gs = next(r for r in self.rows if r['family'] == 'GH01')
        self.items = blocks.block_detail(self.gs, self.settings)
        self.targets = [s for s in self.items if s['target']]

    def submit(self, target, values, coder='C01'):
        suggestion = labels.suggestion_for(target, labels.predictions(self.gs))
        return labels.submit(self.project, self.settings, coder, self.gs, target, values, 'blind', suggestion, 12.3)

    def test_record_keeps_lena_fields_and_resubmission_supersedes(self):
        before = self.recordings_digest()
        first = self.submit(self.targets[0], complete())
        self.assertEqual(
            (first['lena_speaker'], first['mode'], first['split'], first['boundary_3code']),
            ('FAN', 'blind', 'GS', 'B0'),
        )
        self.assertEqual(first['utterance_id'], f"{self.gs['block_id']}:1")
        self.assertIn(first['predicted_register'], ('CDS', 'ADS', 'unknown'))
        self.assertEqual(first['seconds_spent'], 12.3)
        second = self.submit(
            self.targets[0],
            complete(register='ADS', addressee='adult', boundary='B3', boundary_reasons=['mixed_register']),
        )
        self.assertEqual(second['supersedes'], first['record_id'])
        lines = (self.project / 'labels' / 'C01.jsonl').read_text(encoding='utf-8').splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(json.loads(lines[0])['register'], 'CDS', 'the first record is never rewritten')
        latest = labels.current(labels.read(self.project, 'C01'))
        self.assertEqual(latest[(self.gs['block_id'], 1)]['boundary_3code'], 'B2')
        self.assertEqual(self.recordings_digest(), before)

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, 'not in the coder roster'):
            self.submit(self.targets[0], complete(), coder='X99')
        with self.assertRaisesRegex(ValueError, 'Missing or invalid: addressee'):
            self.submit(self.targets[0], complete(addressee=''))
        context = next(s for s in self.items if not s['target'])
        with self.assertRaisesRegex(ValueError, 'Context segments are not coded'):
            self.submit(context, complete())
        self.assertFalse((self.project / 'labels' / 'C01.jsonl').exists())

    def test_review_and_correction_queues(self):
        self.submit(self.targets[0], complete(confidentiality='sensitive'))
        self.submit(
            self.targets[1],
            complete(confidentiality='uncertain', boundary='B2', boundary_reasons=['truncated_end']),
            coder='C02',
        )
        review, flagged = labels.review_queue(self.project, self.settings)
        self.assertEqual([r['confidentiality'] for r in review], ['sensitive', 'uncertain'])
        self.assertEqual(flagged, [self.gs['block_id']])
        corrections = labels.correction_queue(self.project, self.settings)
        self.assertEqual([(r['coder'], r['target_number']) for r in corrections], [('C02', 2)])


class CodingTabTests(Project):
    def setUp(self):
        super().setUp()
        blocks.build_index(self.project)
        self.errors, self.played = [], []
        patch.object(
            app.messagebox, 'showerror', side_effect=lambda title, text, **kw: self.errors.append(str(text))
        ).start()
        patch('winsound.PlaySound', side_effect=lambda path, flags: self.played.append(path)).start()
        self.addCleanup(patch.stopall)
        self.tk = tk.Tk()
        self.tk.withdraw()
        self.application = app.Application(self.tk)
        self.application.stage1_load(self.project)
        self.tk.update()

    def tearDown(self):
        try:
            self.application.close()
        finally:
            try:
                self.tk.destroy()
            except tk.TclError:
                pass
            super().tearDown()

    def open_block(self, family):
        a = self.application
        a.coding_coder.set('C03')
        a.coding_family.set(family)
        a.coding_refresh()
        a.coding_tree.selection_set('0')
        self.tk.update()

    def fill(self, **change):
        a = self.application
        for key, value in complete(**change).items():
            if key == 'boundary_reasons':
                for reason, var in a.coding_reasons.items():
                    var.set(reason in value)
            else:
                a.coding_vars[key].set(value)

    def test_blind_block_hides_predictions_and_unlocks_after_listening(self):
        a = self.application
        self.assertEqual(a.coding_coder_box.cget('values'), ('C01', 'C02', 'C03', 'C04', 'C05', 'C06'))
        self.open_block('GH01')
        tree = a.coding_target_tree
        self.assertEqual(a.coding_mode(), 'blind')
        self.assertEqual({tree.set(i, 'lena') for i in tree.get_children()}, {'hidden'})
        self.assertEqual({tree.set(i, 'suggestion') for i in tree.get_children()}, {'hidden'})
        self.assertEqual(a.coding_widgets[0].cget('state'), 'disabled')
        self.assertEqual(a.coding_vars['speaker'].get(), '', 'blind forms start empty')
        a.coding_submit()
        self.assertIn('Play the whole block', self.errors[-1])
        a.coding_play_block()
        self.assertEqual(a.coding_widgets[0].cget('state'), 'normal')
        self.fill(speaker='MAN')
        a.coding_submit()
        self.tk.update()
        record = labels.read(self.project, 'C03')[-1]
        self.assertEqual(
            (record['mode'], record['speaker'], record['lena_speaker'], record['target_number']),
            ('blind', 'MAN', 'FAN', 1),
        )
        self.assertEqual(tree.selection(), ('1',), 'moves to the next uncoded target')
        self.assertEqual(tree.set('0', 'lena'), 'FAN', 'predictions appear once the target is submitted')
        self.assertEqual(tree.set('1', 'lena'), 'hidden')
        self.assertEqual(a.coding_tree.set(a.coding_tree.selection()[0], 'coded'), '1 of 2')
        self.assertEqual(len(self.errors), 1)

    def test_assisted_block_prefills_predictions(self):
        a = self.application
        self.open_block('ZZ99')
        self.assertEqual(a.coding_mode(), 'assisted')
        self.assertEqual(a.coding_target_tree.set('0', 'lena'), 'FAN')
        self.assertEqual(a.coding_vars['speaker'].get(), 'FAN')
        a.coding_play_block()
        self.fill(addressee='', confidentiality='uncertain')
        a.coding_submit()
        self.assertEqual(self.errors, [])
        self.assertEqual(labels.read(self.project, 'C03')[-1]['mode'], 'assisted')
        a.coding_show.set('Started')
        a.coding_refresh()
        self.assertEqual(len(a.coding_tree.get_children()), 1)

    def test_next_step_says_how_to_unlock_the_form(self):
        a = self.application
        a.coding_coder.set('')
        a.coding_refresh()
        self.assertIn('coder ID', a.coding_step.get())
        self.open_block('GH01')
        self.assertIn('press Play whole block', a.coding_step.get())
        self.assertEqual(str(a.coding_block_button.cget('style')), 'Accent.TButton', 'the button to press stands out')
        a.coding_play_block()
        self.assertIn('Labels unlocked', a.coding_step.get())
        self.assertEqual(str(a.coding_block_button.cget('style')), 'TButton')

    def test_unknown_goes_to_the_expert_queue(self):
        a = self.application
        self.open_block('GH01')
        a.coding_play_block()
        self.fill(speaker='UNKNOWN', register='UNKNOWN')
        a.coding_submit()
        self.assertEqual(a.coding_message.get(), '')
        self.assertEqual(len(labels.unknown_queue(self.project, a.stage1_settings)), 1)
        a.coding_queues()
        self.tk.update()
        trees = [
            w
            for frame in a.coding_queue_window.winfo_children()
            for w in frame.winfo_children()
            if isinstance(w, ttk.Treeview)
        ]
        self.assertEqual(len(trees[2].get_children()), 1)
        a.coding_queue_window.destroy()

    def test_incomplete_form_is_marked_in_place(self):
        a = self.application
        self.open_block('GH01')
        a.coding_play_block()
        self.fill(speaker='', boundary='B2', boundary_reasons=[])
        a.coding_submit()
        self.assertEqual(self.errors, [])
        self.assertIn('Missing or invalid: speaker', a.coding_message.get())
        styles = {key: str(label.cget('style')) for key, label in a.coding_row_labels.items()}
        self.assertEqual(styles['speaker'], 'Invalid.TLabel')
        self.assertEqual(styles['boundary_reasons'], 'Invalid.TLabel')
        self.assertEqual(styles['register'], 'TLabel')
        self.assertEqual(labels.read(self.project, 'C03'), [])
        self.fill(speaker='FAN', boundary='B2', boundary_reasons=['noise'])
        self.assertEqual(a.coding_message.get(), '')

    def test_existing_assignment_greys_out_create_and_fixes_the_settings(self):
        a = self.application
        self.assertEqual(str(a.stage1_assign_button.cget('state')), 'normal')
        (self.project / 'assignment.json').write_text(
            json.dumps(dict(settings_sha256='not these settings', assignments={})), encoding='utf-8'
        )
        a.stage1_load(self.project)
        self.tk.update()
        self.assertEqual(str(a.stage1_assign_button.cget('state')), 'disabled')
        self.assertEqual(a.stage1_assign_button.cget('text'), 'Assignment made')
        # Settings that no longer match the assignment pause coding instead of opening every block.
        a.coding_coder.set('C03')
        a.coding_refresh()
        self.assertEqual(len(a.coding_tree.get_children()), 0)
        self.assertIn('coding is paused', a.coding_status.get())
        a.coding_create_assignment()
        self.assertIn('nothing was changed', self.errors[-1])
        self.assertNotIn('.py', self.errors[-1])
        a.stage1_scan()
        self.assertIn('settings are fixed', self.errors[-1])

    def test_queue_window_lists_flagged_items(self):
        a = self.application
        self.open_block('GH01')
        a.coding_play_block()
        self.fill(confidentiality='sensitive', boundary='B2', boundary_reasons=['noise'])
        a.coding_submit()
        a.coding_queues()
        self.tk.update()
        trees = [
            w
            for frame in a.coding_queue_window.winfo_children()
            for w in frame.winfo_children()
            if isinstance(w, ttk.Treeview)
        ]
        self.assertEqual([len(t.get_children()) for t in trees], [1, 1, 0])
        a.coding_queue_window.destroy()


if __name__ == '__main__':
    unittest.main()
