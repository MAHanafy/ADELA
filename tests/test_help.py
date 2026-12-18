"""The user guide, help for each screen, hover tips, practice material and the problem report."""

import json
import re
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from tkinter import ttk
from unittest.mock import patch
from urllib.parse import unquote, urlparse
from urllib.request import urlopen

import app
import errors
import guide
import help_ui
import help_viewer
import home_ui

from .test_automation import Fixture


class GuideTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name)

    def test_headings_get_the_anchors_github_gives_them(self):
        self.assertEqual(guide.slug('Listen, label and approve'), 'listen-label-and-approve')
        self.assertEqual(guide.slug("What's new"), 'whats-new')
        self.assertEqual(guide.slug('Set up a Stage 1 project'), 'set-up-a-stage-1-project')

    def test_every_page_link_and_picture_resolves_on_github(self):
        texts = {page: guide.source_path(page).read_text(encoding='utf-8') for page in guide.PAGES}
        for page, text in texts.items():
            self.assertTrue(text.startswith('# '), f'{page} starts with its title')
            folder = guide.source_path(page).parent
            for target in re.findall(r'!?\[[^\]]*\]\(([^)\s]+)\)', text):
                if target.startswith(('http://', 'https://')):
                    continue
                path, _, section = target.partition('#')
                if path:
                    self.assertTrue((folder / unquote(path)).exists(), f'{page}: {target}')
                if section:
                    linked = (folder / path).resolve() if path else guide.source_path(page)
                    self.assertIn(section, guide.anchors(linked.read_text(encoding='utf-8')), f'{page}: {target}')

    def test_readme_links_and_pictures_resolve(self):
        for readme in (guide.BASE / 'README.md', guide.BASE.parent / 'README.md'):
            if not readme.is_file():
                continue
            text = readme.read_text(encoding='utf-8')
            for target in re.findall(r'!?\[[^\]]*\]\(([^)\s]+)\)', text):
                path = target.partition('#')[0]
                if path and not target.startswith(('http://', 'https://')):
                    self.assertTrue((readme.parent / unquote(path)).exists(), f'{readme}: {target}')
        self.assertIn('Version ' + app.automation.VERSION, (guide.BASE / 'README.md').read_text(encoding='utf-8'))

    def test_built_guide_links_pictures_and_search_resolve_offline(self):
        index = guide.build(self.out)
        self.assertEqual(index, self.out / 'guide' / 'index.html')
        pages = sorted((self.out / 'guide').glob('*.html'))
        self.assertEqual(len(pages), len(guide.PAGES))
        ids = {p.name: set(re.findall(r'id="([^"]+)"', p.read_text(encoding='utf-8'))) for p in pages}
        for page in pages:
            text = page.read_text(encoding='utf-8')
            self.assertIn('ADELA user guide', text)
            for target in re.findall(r'(?:href|src)="([^"]+)"', text):
                if target.startswith(('http://', 'https://')):
                    continue
                path, _, section = target.partition('#')
                if path:
                    self.assertTrue((page.parent / path).is_file(), f'{page.name}: {target}')
                if section:
                    self.assertIn(section, ids[path or page.name], f'{page.name}: {target}')
        search = (self.out / 'guide' / 'search-index.js').read_text(encoding='utf-8')
        records = json.loads(search.removeprefix('window.ADELA_SEARCH = ').rstrip().removesuffix(';'))
        self.assertEqual({r['url'].split('#')[0] for r in records}, {p.name for p in pages})
        self.assertTrue(any('Trust' in r['text'] for r in records))
        self.assertNotIn(' .', next(r['text'] for r in records if 'Trust' in r['text']))

    def test_a_section_opens_through_a_local_forwarding_page(self):
        guide.build(self.out)
        plain = guide.page_file(self.out, 'glossary.md')
        self.assertEqual(plain.name, 'glossary.html')
        jump = guide.page_file(self.out, 'pilot-review.md', 'edit-in-praat')
        self.assertIn('pilot-review.html#edit-in-praat', jump.read_text(encoding='utf-8'))

    def test_build_again_leaves_unchanged_files_alone(self):
        guide.build(self.out)
        page = self.out / 'guide' / 'glossary.html'
        stamp = page.stat().st_mtime_ns
        time.sleep(0.02)
        guide.build(self.out)
        self.assertEqual(page.stat().st_mtime_ns, stamp)


class ErrorLogTests(unittest.TestCase):
    def test_recent_returns_the_last_entries_with_their_tracebacks(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(errors, 'LOG_DIR', folder):
            for number in range(4):
                try:
                    raise RuntimeError(f'problem {number}')
                except RuntimeError as error:
                    errors.record(error)
            recent = errors.recent(count=2)
        self.assertEqual(len(recent), 2)
        self.assertIn('problem 2', recent[0])
        self.assertIn('problem 3', recent[1])
        self.assertTrue(recent[1].startswith('{"utc"'))


class HelpUITests(Fixture):
    def setUp(self):
        super().setUp()
        self.sound_patch = patch('winsound.PlaySound')
        self.sound_patch.start()
        self.infos, self.errors = [], []
        patch.object(app.messagebox, 'showinfo', side_effect=lambda t, m, **k: self.infos.append(str(m))).start()
        patch.object(app.messagebox, 'showerror', side_effect=lambda t, m, **k: self.errors.append(str(m))).start()
        self.addCleanup(patch.stopall)
        self.opened = []
        patch.object(help_ui.webbrowser, 'open', side_effect=lambda url: self.opened.append(url) or True).start()
        self.window = tk.Tk()
        self.window.withdraw()
        self.application = app.Application(self.window)
        self.application.help_dir = self.root / 'help'
        self.application.practice_dir = self.root / 'practice'
        self.window.update()

    def tearDown(self):
        try:
            self.application.dirty = False
            self.application.close()
        finally:
            try:
                self.window.destroy()
            except tk.TclError:
                pass
            self.sound_patch.stop()
            super().tearDown()

    def test_every_screen_has_a_help_page_and_section(self):
        for name, (page, section) in help_ui.SCREEN_HELP.items():
            self.assertIsInstance(getattr(self.application, name), ttk.Frame)
            self.assertIn(page, guide.PAGES)
            if section:
                self.assertIn(section, guide.anchors(guide.source_path(page).read_text(encoding='utf-8')), name)
        self.assertEqual(set(help_ui.SCREEN_HELP), set(home_ui.PAGES), 'every screen has a help entry')

    def test_f1_opens_the_page_for_the_current_screen_in_adelas_own_window(self):
        a = self.application
        a.show_page(a.coding_tab)
        viewer = a.show_screen_help()
        self.assertEqual(viewer.page, 'stage1-coding.md')
        self.assertEqual(self.opened, [], 'no web browser is needed')
        a.show_page(a.guided_tab)
        self.assertTrue(self.window.bind('<F1>'))
        self.assertIs(a.show_screen_help(), viewer, 'the same window is reused')
        self.assertEqual(viewer.page, 'pilot-review.md')
        self.assertIn('listen-label-and-approve', viewer.sections())
        self.window.update()
        self.assertGreater(viewer.text.yview()[0], 0, 'scrolled to the section')
        a.help_link.invoke()
        self.assertEqual(viewer.page, 'pilot-review.md')
        self.assertEqual(self.errors, [])

    def test_guide_window_shows_every_page_with_links_pictures_and_back(self):
        viewer = self.application.open_guide()
        for page in guide.PAGES:
            viewer.show(page)
            self.window.update()
            self.assertTrue(viewer.text.get('1.0', 'end').strip(), page)
            for target in viewer.links.values():
                if target[0] == 'page':
                    self.assertIn(target[1], guide.PAGES)
                    if target[2]:
                        text = guide.source_path(target[1]).read_text(encoding='utf-8')
                        self.assertIn(target[2], guide.anchors(text), f'{page} links to a missing section')
                elif target[0] == 'file':
                    self.assertTrue(Path(target[1]).exists(), target)
        viewer.show('getting-started.md')
        self.assertGreater(len(viewer.images), 0, 'pictures are shown')
        link = next(name for name, target in viewer.links.items() if target[0] == 'page')
        viewer.follow(link)
        self.assertNotEqual(viewer.page, 'getting-started.md')
        viewer.back()
        self.assertEqual(viewer.page, 'getting-started.md')
        viewer.show('glossary.md')
        self.assertIn('Adult-directed speech', viewer.text.get('1.0', 'end'), 'tables are drawn')
        self.assertEqual(self.opened, [])
        self.assertEqual(self.errors, [])

    def test_guide_window_side_menu_looks_like_the_web_guide(self):
        viewer = self.application.open_guide('pilot-review.md')
        self.window.update()
        words = viewer.nav.titles()
        for page in guide.PAGES:
            self.assertIn(help_viewer.page_title(page), words, 'every page is listed')
        self.assertIn('Listen, label and approve', words, 'the sections of the open page are listed under it')
        viewer.go_to_section('the-review-table')
        self.window.update()
        self.assertGreater(viewer.text.yview()[0], 0)
        self.assertEqual(viewer.nav.active_section, 'the-review-table')
        viewer.show('glossary.md')
        self.assertNotIn('Listen, label and approve', viewer.nav.titles(), 'only the open page shows its sections')
        pager = [target for target in viewer.links.values() if target[0] == 'page']
        self.assertIn(('page', 'shortcuts.md', None), pager, 'Previous')
        self.assertIn(('page', 'troubleshooting.md', None), pager, 'Next')

    def test_guide_window_search_finds_pages_and_marks_the_words(self):
        viewer = self.application.open_guide()
        viewer.query.set('Not labelled yet')
        results = viewer.find()
        self.assertIn('glossary.md', [page for page, _ in results])
        viewer.show_found('glossary.md', 'labelled')
        self.assertTrue(viewer.text.tag_ranges('found'))
        viewer.query.set('zzqx nothing')
        self.assertEqual(viewer.find(), [])
        self.assertIn('No page of the guide', viewer.text.get('1.0', 'end'))
        viewer.back()
        self.assertEqual(viewer.page, 'glossary.md')

    def test_guide_window_reopens_after_it_is_closed(self):
        first = self.application.open_guide('glossary.md')
        first.close()
        second = self.application.open_guide('shortcuts.md')
        self.assertIsNot(first, second)
        self.assertTrue(second.exists())

    def test_guide_is_served_as_a_web_page_from_this_computer_only(self):
        self.application.open_guide_in_browser('getting-started.md')
        url = self.opened[-1]
        self.assertEqual(urlparse(url).hostname, '127.0.0.1')
        with urlopen(url, timeout=5) as response:
            self.assertEqual(response.headers.get_content_type(), 'text/html')
            self.assertIn(b'Getting started', response.read())
        self.application.open_guide_in_browser('pilot-review.md', 'listen-label-and-approve')
        self.assertTrue(self.opened[-1].endswith('/guide/pilot-review.html#listen-label-and-approve'))
        self.assertEqual(self.errors, [])

    def test_guide_window_offers_the_browser(self):
        viewer = self.application.open_guide('glossary.md')
        button = next(
            child
            for frame in viewer.window.winfo_children()
            for child in frame.winfo_children()
            if isinstance(child, ttk.Button) and child.cget('text') == 'Open in web browser'
        )
        self.assertTrue(hasattr(button, 'tooltip'))
        button.invoke()
        self.assertIn('/guide/glossary.html', self.opened[-1])

    def test_online_guide_is_the_fallback(self):
        with patch.object(help_ui.guide_server, 'address', side_effect=OSError('no port')):
            with patch.object(help_ui.webbrowser, 'open', side_effect=[False, True]) as opened:
                self.application.open_guide_in_browser('glossary.md')
        self.assertTrue(opened.call_args_list[-1].args[0].startswith('https://github.com/MAHanafy/ADELA/'))
        self.assertEqual(self.errors, [])

    def test_a_browser_that_does_not_open_is_explained(self):
        with patch.object(help_ui.webbrowser, 'open', return_value=False):
            self.assertIsNone(self.application.open_guide_in_browser('glossary.md'))
        self.assertIn('Help > User guide', self.errors[-1])

    def test_every_button_and_check_box_has_a_tip_and_every_tip_has_a_control(self):
        texts = set()

        def walk(widget):
            if isinstance(widget, (ttk.Button, ttk.Checkbutton)):
                texts.add(str(widget.cget('text')))
                self.assertTrue(hasattr(widget, 'tooltip'), f'{widget.cget("text")!r} has no tip')
            for child in widget.winfo_children():
                walk(child)

        walk(self.window)
        self.assertEqual(set(help_ui.TIPS) - texts, set(), 'tips for controls that do not exist')
        self.assertGreater(len(self.application.tooltips), 80)

    def test_tooltip_shows_and_hides(self):
        button = self.application.home_buttons['Start coding']
        self.window.attributes('-alpha', 0)
        self.window.deiconify()
        self.window.update()
        button.tooltip.show()
        window = button.tooltip.window
        self.assertIsNotNone(window)
        label = window.winfo_children()[0]
        self.assertEqual(label.cget('text'), help_ui.TIPS['Start coding'])
        button.tooltip.hide()
        self.assertIsNone(button.tooltip.window)
        self.assertFalse(window.winfo_exists())

    def test_problem_report_holds_version_and_recent_errors_without_the_home_folder(self):
        a = self.application
        with patch.object(errors, 'LOG_DIR', self.root / 'logs'):
            try:
                raise RuntimeError('practice failure')
            except RuntimeError as error:
                errors.record(error)
            local = patch.dict(help_ui.os.environ, {'LOCALAPPDATA': str(self.root / 'local')})
            with local, patch.object(help_ui.Path, 'home', return_value=self.root):
                window = a.report_problem()
        text = window.box.get('1.0', 'end')
        self.assertIn('ADELA ' + app.automation.VERSION, text)
        self.assertIn('practice failure', text)
        self.assertIn('%USERPROFILE%', text)
        self.assertNotIn(str(self.root), text)
        window.copy()
        self.assertIn('practice failure', self.window.clipboard_get())
        window.destroy()

    def test_coders_open_projects_and_supervisor_actions_are_on_the_supervisor_tab(self):
        def buttons(widget):
            found = [widget.cget('text')] if isinstance(widget, ttk.Button) else []
            for child in widget.winfo_children():
                found += buttons(child)
            return found

        supervisor = {'Create assignment', 'Review queues', 'Agreement report'}
        coding = buttons(self.application.coding_tab)
        self.assertIn('Open project', coding)
        self.assertFalse(supervisor & set(coding))
        self.assertLessEqual(supervisor, set(buttons(self.application.stage1_tab)))
        menu = self.application.menu.nametowidget(self.application.menu.entrycget(0, 'menu'))
        labels = [menu.entrycget(i, 'label') for i in range(menu.index('end') + 1) if menu.type(i) == 'command']
        self.assertIn('Open Stage 1 project…', labels)

    def wait_for_run(self):
        for _ in range(200):
            self.window.update()
            if self.application.run is not None and not self.application.busy:
                return
            time.sleep(0.05)
        self.fail('the practice run did not open')

    def test_practice_recording_opens_in_guided_review(self):
        a = self.application
        a.home_buttons['Try a practice recording'].invoke()
        self.wait_for_run()
        self.assertEqual(a.current_page(), str(a.guided_tab))
        # Resolved, because a temporary folder can be given by its short 8.3 name.
        self.assertTrue(Path(a.run).resolve().is_relative_to((self.root / 'practice' / 'runs').resolve()))
        self.assertEqual(len([r for r in a.rows if r['speaker_speech']]), 9)
        self.assertIn('generated tones', self.infos[-1])
        self.assertEqual(self.errors, [])

    def test_practice_stage1_project_opens_for_coder_c01(self):
        a = self.application
        a.home_buttons['Practice coding with sample blocks'].invoke()
        self.assertEqual(self.errors, [])
        self.assertEqual(a.current_page(), str(a.coding_tab))
        self.assertEqual(a.coding_coder.get(), 'C01')
        self.assertTrue(Path(a.stage1_project).resolve().is_relative_to((self.root / 'practice').resolve()))
        self.assertGreater(len(a.coding_tree.get_children()), 0)
        labels = a.stage1_project / 'labels'
        labels.mkdir(exist_ok=True)
        (labels / 'keep.txt').write_text('kept', encoding='utf-8')
        a.practice_stage1()
        self.assertTrue((labels / 'keep.txt').is_file(), 'the practice project is reused, not rebuilt')
        self.assertIn('made-up families', self.infos[-1])


class PracticeTests(unittest.TestCase):
    def test_practice_files_are_synthetic_and_paired(self):
        import practice

        with tempfile.TemporaryDirectory() as folder:
            wav, its = practice.recording(folder)
            self.assertEqual(wav.stem, its.stem)
            self.assertIn('<Conversation', its.read_text(encoding='utf-8'))
            self.assertGreater(wav.stat().st_size, practice.RATE * practice.SECONDS)


if __name__ == '__main__':
    unittest.main()
