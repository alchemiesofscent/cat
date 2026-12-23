"""Offline regression tests for the editorial review packet."""
import csv
import json
import unittest
from collections import Counter
from ms_review import HERE, apply_heidelberg, review_rows, apply_reading, INDEX, compare, library_match, reconcile, vision_match


class ReviewTest(unittest.TestCase):
    def test_library_selection(self):
        url = 'https://www.internetculturale.it/viewer?objectIndex=598'
        source = dict(url=url, shelf='Marc. gr. 269', selector='598', label='293v')
        def match(target, **changes):
            return library_match({**source, **changes}, 'work', source['shelf'], url, target)
        self.assertTrue(match('293v'))
        self.assertFalse(match('293bisv'))
        self.assertFalse(match('293'))
        self.assertFalse(match('293v', selector='600'))
        self.assertFalse(match('293v', url=url+'0'))
        self.assertFalse(match('293v', shelf='Marc. gr. 257'))
        self.assertFalse(match('', fragmentWork='other'))
        self.assertFalse(match('293v', fragmentWork='work'))

    def test_vision_requires_two_matching_spreads(self):
        record = dict(images=['before','linked','after'], status='Same start',
                      verified=False, conflict=False, linked=True, target='12')
        row = dict(right_recto='12', neighbor_recto='11', neighbor_image='before')
        def check(**changes):
            return vision_match({**record, **changes}, {'linked':row})
        self.assertEqual(check(), dict(right=12, neighbor=11, step=-1))
        self.assertEqual(check(target='11v'), check())
        for change in (dict(verified=True), dict(linked=False), dict(conflict=True),
                       dict(status='Different start'), dict(target='12v'), dict(target='11r'),
                       dict(target='12bis'), dict(images=['other','linked','after']),
                       dict(images=['before','other','after'])):
            self.assertIsNone(check(**change))
        row.update(neighbor_recto='10')
        self.assertIsNone(check())
        row.update(neighbor_recto='13', neighbor_image='after')
        self.assertEqual(check()['step'], 1)
        self.assertIsNone(check(target='11v'))

    def test_compare(self):
        self.assertEqual(compare('1r',['001--6']), 'Same start')
        self.assertEqual(compare('1v',['001-6']), 'Within range')
        self.assertEqual(compare('1',['001v-6']), 'Different start')
        self.assertEqual(compare('293v',['293bisv-297']), 'Unclear')
        self.assertEqual(compare('3',['', '003-20']), 'Same start')
        self.assertEqual(compare('', ['003-20']), 'Unclear')
        self.assertEqual(compare('2', []), 'No witness')

    def test_reading_requires_original_identity_and_image(self):
        record = dict(id='test', work='a', shelf='ms', url='url', target='42v', verified=False,
                      conflict=False, images=['before','linked','after'])
        reading = dict(record, image='linked', source='', kind='opening', evidence='Heading')
        for k in ('id','work','shelf','target','url','image'):
            with self.assertRaises(ValueError):
                apply_reading(record.copy(), {**reading, k:'changed'})
        with self.assertRaises(ValueError):
            apply_reading(record.copy(), dict(reading, kind='rectos', source='elsewhere'))
        apply_reading(record, reading)
        self.assertFalse(record['verified'])
        self.assertEqual(record['vision']['kind'],'opening')

    def test_heidelberg_requires_exact_leaf(self):
        with (HERE/'heidelberg.csv').open() as f:
            entry = next(r for r in csv.DictReader(f) if r['work'] == 'galenus-069' and r['target']=='3rv')
        record = dict(entry, verified=False, conflict=False)
        for changes in (dict(target='3v'), dict(label='3v'), dict(source='https://example.org'),
                        dict(section_link=entry['section_link'][:-1]+'2'),
                        dict(canvas=entry['canvas'][:-1]+'2'),
                        dict(image=entry['image'].replace('_fa_', '_cy_'))):
            with self.assertRaises(ValueError):
                apply_heidelberg(record, dict(entry, **changes))
        apply_heidelberg(record, entry)
        self.assertTrue(record['verified'])
        self.assertEqual(record['label'], '3r')

    def test_snapshot(self):
        rows = review_rows()
        self.assertEqual(sum(r['folio']=='unchecked folio' for r in rows),438)
        records = list(reconcile(rows, json.loads(INDEX.read_text())))
        self.assertEqual(len(set(r['id'] for r in records)), 442)
        self.assertEqual(Counter(r['status'] for r in records), {
            'Same start':308, 'Within range':32, 'No witness':47, 'Unclear':6, 'Different start':49})
        self.assertEqual([r['work'] for r in records if r['verified'] and not r.get('libraryIndex')], ['dioscorides-002'])
        self.assertEqual({r['url'].split('#')[1]:r['label'] for r in records
                          if r['verification']=='Bamberg structural index'},
                         {'0149':'72r', '0051':'23r', '0188':'93v'})
        self.assertEqual(sum(r['verified'] for r in records), 75)
        self.assertEqual(Counter(r['verification'] for r in records if r['verified'] and r.get('libraryImage')),
                         {'Heidelberg IIIF':2, 'Heidelberg index and Vatican IIIF':14,
                          'Marciana page index':38, 'Wolfenbüttel page selector':3,
                          'Berlin Papyrus Database':3, 'Munich fragment record':1, 'Zwickau viewer label':1})
        hd = [r for r in records if r.get('sectionLink')]
        self.assertEqual(len(hd), 21)
        self.assertEqual({r['work']:r['replacement']['url'].split('/')[-1] for r in hd if 'replacement' in r},
                         {'johannes-alexandrinus-002':'0306', 'galenus-077':'0009', 'galenus-070':'0214',
                          'galenus-079':'0058', 'galenus-053':'0105'})
        self.assertEqual({r['label'] for r in hd if r['work'].startswith('hippocrates')}, {'262r','279r'})
        checks = [r for r in records if r.get('workCheck')]
        self.assertEqual(len(checks), 8)
        self.assertTrue(all('url' not in r['workCheck'] for r in checks))
        self.assertEqual(sum('replacement' in r for r in records),46)
        self.assertTrue(all(not r['verified'] and 'vision' not in r for r in records if 'replacement' in r))
        self.assertEqual(sum(r['verification']=='Vatican structural index' for r in records), 8)
        self.assertEqual(sum(r['verification']=='Heidelberg contents index' for r in records), 1)
        self.assertTrue(all(not r['verified'] and not r.get('vision') for r in checks))
        shared = {r['work']:r['verified'] for r in records if r['shelf']=='Marc. gr. 269' and r['target']=='385r'}
        self.assertEqual(shared, {'hippocrates-039':True, 'hippocrates-040':False})
        self.assertEqual(sum(r['conflict'] for r in records), 5)
        self.assertEqual(sum('images' in r for r in records), 355)
        self.assertEqual(Counter(r['vision'].get('kind','spread') for r in records if 'vision' in r),
                         {'spread':151,'opening':91,'rectos':7,'leaf':4})
        self.assertEqual(sum('step' in r.get('vision', {}) and r['target'].endswith('v') for r in records),49)
        self.assertFalse(any(r['verified'] and 'vision' in r for r in records))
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
