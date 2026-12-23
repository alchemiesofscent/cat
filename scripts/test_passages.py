"""Offline checks for page citations and published manuscript links."""
import csv
import html
import json
import re
import unittest
from collections import Counter
from kuhn import DATA
import openings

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

    def test_vatican_copy(self):
        source = 'https://digi.ub.uni-heidelberg.de/diglit/bav_pal_gr_54/0213'
        dest = 'https://digi.vatlib.it/view/MSS_Pal.gr.54/0214'
        self.assertTrue(openings.vatican_copy(source, dest))
        for url in (dest+'0', dest.replace('gr.', 'lat.'), dest.replace('54', '55'),
                    dest.replace('vatlib.it', 'vatlib.it.invalid')):
            self.assertFalse(openings.vatican_copy(source, url))

    def test_audit(self):
        with (DATA / 'ms-audit.csv').open() as f:
            baseline = {openings.key(r):r for r in csv.DictReader(f) if r['action'] != 'held'}
        expected = Counter(r['url'] for r in baseline.values())
        catalogue = json.loads((DOCS/'catalogue.json').read_text())
        works = {w['id']:w for a in catalogue['authors'] for w in a['works']}
        for edit in openings.corrections():
            original = baseline.pop(openings.key(edit))
            expected[original['url']] -= 1
            if edit.get('hold'):
                self.assertFalse(any(m['url'] == original['url'] for m in works[edit['work']]['mss']))
                continue
            if edit.get('duplicate'):
                dest = edit['replace']
                self.assertEqual(expected[dest['url']], 1)
                self.assertFalse(any(m['shelfmark']==edit['shelfmark'] for m in works[edit['work']]['mss']))
                self.assertEqual(sum(m['shelfmark']==edit['shelfmark'] and m['start']==dest['start']
                                     for m in works[dest['work']]['mss']), 1)
                continue
            for dest in [edit['replace']] + ([edit['add']] if 'add' in edit else []):
                expected[dest['url']] += 1
                self.assertTrue(any(m['shelfmark'] == edit['shelfmark'] and
                                    all(m[k] == dest[k] for k in ('url','start','folios'))
                                    for m in works[dest['work']]['mss']), dest)
        copies = [m['start'] for m in works['hippocrates-047']['mss'] if m['shelfmark']=='Vat. gr. 276']
        self.assertCountEqual(copies, ['119r','184v'])
        for pattern in ['authors/*.html', 'manuscripts.html']:
            actual = Counter(html.unescape(link) for file in DOCS.glob(pattern)
                             for link in re.findall(r'class="go" href="([^"]+)"', file.read_text()))
            self.assertFalse(expected - actual, expected - actual)


if __name__ == '__main__':
    unittest.main()
