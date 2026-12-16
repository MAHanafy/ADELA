"""The citation files agree with each other and with the application version."""

import json
import re
import unittest

import automation
import paths


class CitationTests(unittest.TestCase):
    def setUp(self):
        self.cff = (paths.ROOT / 'CITATION.cff').read_text(encoding='utf-8')
        self.zenodo = json.loads((paths.ROOT / '.zenodo.json').read_text(encoding='utf-8'))

    def field(self, name):
        match = re.search(rf'^{name}: *"?([^"\n]+)"?$', self.cff, re.MULTILINE)
        self.assertIsNotNone(match, f'CITATION.cff has no {name}')
        return match.group(1).strip()

    def test_citation_version_matches_application(self):
        self.assertEqual(self.field('version'), automation.VERSION)
        self.assertRegex(self.field('date-released'), r'^\d{4}-\d{2}-\d{2}$')

    def test_zenodo_metadata_matches_citation(self):
        self.assertEqual(self.zenodo['title'], self.field('title'))
        self.assertEqual(self.zenodo['license'], self.field('license').lower())
        self.assertEqual(self.zenodo['upload_type'], 'software')
        names = [c['name'] for c in self.zenodo['creators']]
        self.assertEqual(names, ['Hanafy, Mohamed', 'Kondaurova, Maria', 'Popa, Dan', 'VanDam, Mark'])
        cff_names = re.findall(r'- family-names: (.+)\n +given-names: (.+)', self.cff)
        self.assertEqual([f'{family}, {given}' for family, given in cff_names], names)
        self.assertNotIn('version', self.zenodo, 'Zenodo takes the version from the release tag')

    def test_readme_reference_names_current_version(self):
        readme = (paths.ROOT / 'README.md').read_text(encoding='utf-8')
        self.assertIn(f'(Version {automation.VERSION}) [Computer software]', readme)
        self.assertIn(f'version = {{{automation.VERSION}}}', readme)


if __name__ == '__main__':
    unittest.main()
