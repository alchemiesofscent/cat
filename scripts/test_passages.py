"""Offline checks for page citations and published manuscript links."""
import csv
import html
import json
import re
import unittest
from collections import Counter
from kuhn import DATA

DOCS = DATA.parent / 'docs'
WORKS = json.loads((DATA / 'passages.json').read_text())['works']


class PageTest(unittest.TestCase):
    def test_links(self):
        for author in ['galenus', 'hippocrates']:
            page = (DOCS / 'authors' / (author + '.html')).read_text()
            ids = set(re.findall(r'id="([^"]+)"', page))
            for key, work in WORKS.items():
                if not key.startswith(author):
                    continue
                self.assertIn(key, ids)
                self.assertTrue(work['pages'])
                for v, a, b, source, book, chapter, _, _ in work['parts']:
                    self.assertTrue(any(vol == v and low <= a <= b <= high
                                        for vol, low, high in work['pages']), (key, v, a, b))
                    if author == 'galenus' and chapter:
                        prefix = key + '-' + source + ('-b' + book if book else '')
                        self.assertTrue(prefix + '-c' + chapter in ids, prefix)

    def test_boundaries(self):
        def parts(key, vol, n):
            return [r[4:] for r in WORKS[key]['parts'] if r[0] == vol and r[1] <= n <= r[2]]
        self.assertIn(['1', '2', '', '1'], parts('galenus-070', 'XII', 381))
        self.assertIn(['3', '1', '', '1'], parts('hippocrates-006', 'III', 24))
        self.assertEqual({r[2] for key in WORKS if key.startswith('hippocrates')
                          for r in parts(key, 'IV', 458)}, {'1', '2', '3'})

    def test_audit(self):
        with (DATA / 'ms-audit.csv').open() as f:
            expected = Counter(r['url'] for r in csv.DictReader(f) if r['action'] != 'held')
        for pattern in ['authors/*.html', 'manuscripts.html']:
            actual = Counter(html.unescape(link) for file in DOCS.glob(pattern)
                             for link in re.findall(r'class="go" href="([^"]+)"', file.read_text()))
            self.assertFalse(expected - actual, expected - actual)


if __name__ == '__main__':
    unittest.main()
