"""Offline regression checks for the Galen page and the TEI importer."""
import re
import unittest
import xml.etree.ElementTree as ET
from kuhn import DATA, extract
from kuhn_html import INDEX


class KuhnTest(unittest.TestCase):
    def test_page_boundary(self):
        groups, _ = extract(ET.fromstring("""
        <body><pb n="1.1"/><div subtype="chapter" n="1">a<pb n="1.2"/>b</div>
        <div subtype="chapter" n="2">c<pb n="1.3"/></div>
        <div subtype="chapter" n="3"><lb/>d</div></body>"""))
        self.assertEqual(groups[0]['chapters'], [
            ['1', [['I', 1, 2]]], ['2', [['I', 2, 2]]], ['3', [['I', 3, 3]]]])

    def test_links(self):
        html = (DATA.parent / 'docs/authors/galenus.html').read_text()
        ids = re.findall(r'id="([^"]+)" data-range=', html)
        self.assertEqual(len(ids), 4651)
        self.assertEqual(len(set(ids)), len(ids))
        self.assertIn('id="galenus-070-tlg076-b1-c2" data-range="XII 381 426"', html)
        self.assertIn('id="galenus-070-tlg076-b7-c1" data-range="XIII 1 ', html)
        self.assertIn('chi.16308153&amp;num=378', html)
        self.assertEqual(len(INDEX['volumes']), 22)
        for scans in INDEX['volumes'].values():
            for _, url in scans:
                self.assertIn(f'href="{url}"', html)

    def test_ranges(self):
        for wid, entry in INDEX['works'].items():
            for source in entry['sources']:
                for group in source['groups']:
                    (volume, start, end), = group['pages']
                    for chapter, ((v, a, b),) in group['chapters']:
                        self.assertTrue(volume == v and start <= a <= b <= end, (wid, chapter))
                        if v == 'XVIIA':
                            self.assertTrue(b < 303 or a > 479)


if __name__ == '__main__':
    unittest.main()
