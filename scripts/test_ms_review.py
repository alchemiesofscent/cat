"""Offline regression tests for the editorial review packet."""
import csv
import json
import unittest
from collections import Counter
from ms_review import AUDIT, INDEX, compare, reconcile


class ReviewTest(unittest.TestCase):
    def test_compare(self):
        self.assertEqual(compare('1r',['001--6']), 'Same start')
        self.assertEqual(compare('1v',['001-6']), 'Within range')
        self.assertEqual(compare('1',['001v-6']), 'Different start')
        self.assertEqual(compare('293v',['293bisv-297']), 'Unclear')
        self.assertEqual(compare('3',['', '003-20']), 'Same start')
        self.assertEqual(compare('', ['003-20']), 'Unclear')
        self.assertEqual(compare('2', []), 'No witness')

    def test_snapshot(self):
        with AUDIT.open() as f:
            rows = [r for r in csv.DictReader(f) if r['folio']=='unchecked folio']
        records = list(reconcile(rows, json.loads(INDEX.read_text())))
        self.assertEqual(len(set(r['id'] for r in records)), 438)
        self.assertEqual(Counter(r['status'] for r in records), {
            'Same start':308, 'Within range':32, 'No witness':43, 'Unclear':6, 'Different start':49})
        self.assertEqual([r['work'] for r in records if r['verified'] and not r.get('libraryIndex')], ['dioscorides-002'])
        self.assertEqual({r['url'].split('#')[1]:r['label'] for r in records
                          if r['verified'] and r.get('libraryIndex')},
                         {'0149':'72r', '0051':'23r', '0188':'93v'})
        self.assertEqual(sum(r['conflict'] for r in records), 5)
        self.assertEqual(sum('images' in r for r in records), 351)
        for r in records:
            if r.get('images'):
                self.assertEqual(len(r['images']),3)
                self.assertTrue(r['images'][1].startswith('https://'))
            if r['conflict']:
                self.assertTrue(r['alternatives'])
            if (not r.get('libraryIndex') and r.get('occurrences') != 1) or r['conflict']:
                self.assertFalse(r['verified'])


if __name__ == '__main__':
    unittest.main()
