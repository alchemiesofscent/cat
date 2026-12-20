"""Rebuild Kühn ranges from a local galenus-verbatim/galenus_cts checkout and HathiTrust JSON."""
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data'
API = 'https://catalog.hathitrust.org/api/volumes/full/recordnumber/008881627.json'
ROMAN = 'I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI XVIIA XVIIB XVIIIA XVIIIB XIX XX'.split()
VOLUMES = dict(zip('1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17a 17b 18a 18b 19 20'.split(), ROMAN))
# The catalogue combines several texts under a single entry in these three cases.
EXTRA = {'galenus-042': ['047'], 'galenus-075': ['086'], 'galenus-078': ['090', '091']}


def copies(record):
    out = {v: [] for v in ROMAN}
    for item in record['items']:
        if item['fromRecord'] != '008881627' or item['rightsCode'] != 'pd':
            continue
        n, *part = re.findall(r'\d+', item['enumcron'])
        key = n + ({'1': 'a', '2': 'b'}[part[0]] if part else '')
        out[VOLUMES[key]].append([item['orig'], item['itemURL']])
    for v, scans in out.items():
        scans.sort(key=lambda pair: pair[0] != 'University of Chicago')
        if not scans:
            raise ValueError(f'No scan for {v}')
    return out


def extract(body):
    """Use first and last text on a page, including inline tails after pb and lb."""
    page = None
    groups = []
    active = []
    pages = []

    def mark(text):
        if text and text.strip() and page:
            for spans in active:
                v, n = page
                if not spans or spans[-1][0] != v:
                    spans.append([v, n, n])
                spans[-1][2] = n

    def visit(el, book=''):
        nonlocal page
        tag = el.tag.split('}')[-1]
        if tag == 'pb':
            v, n = el.get('n').split('.')
            page = VOLUMES[v], int(n)
            pages.append(page)
            return
        if tag == 'note':
            return
        kind = el.get('subtype')
        if kind == 'book':
            book = el.attrib['n']
        if kind in ('book', 'chapter', 'work'):
            if kind != 'chapter' or not groups or groups[-1]['book'] != book:
                groups.append(dict(book=book, pages=[], chapters=[]))
            group = groups[-1]
            if kind == 'chapter':
                spans = []
                group['chapters'].append([el.attrib['n'], spans])
            else:
                spans = group['pages']
            active.append(spans)
        mark(el.text)
        for child in el:
            visit(child, book)
            mark(child.tail)
        if kind in ('book', 'chapter', 'work'):
            active.pop()

    visit(body)
    for group in groups:
        if not group['pages']:
            group['pages'] = extent([p for _, spans in group['chapters'] for p in spans])
    return groups, pages


def extent(spans):
    merged = []
    for v, start, end in spans:
        if merged and merged[-1][0] == v:
            merged[-1][2] = end
        else:
            merged.append([v, start, end])
    return merged


def main(checkout, record):
    rev = subprocess.check_output(['git', '-C', checkout, 'rev-parse', 'HEAD'], text=True).strip()
    out = dict(api=API, volumes=copies(json.loads(record.read_text())), revision=rev, works={})
    authors = json.loads((DATA / 'catalogue.json').read_text())['authors']
    for w in next(a for a in authors if a['name'] == 'Galenus')['works']:
        loc = ''.join(t for p in w['prints'] if p['name'].startswith('Kühn') for t, _ in p['loc'])
        ranges = [[v, int(a), int(b)] for v, a, b in re.findall(r'([IVXAB]+), (\d+)-(\d+)', loc)]
        if not ranges:
            continue
        wid = w['id']
        tlg = ''.join(t for t, _ in w['refs']['TLG']).strip().split('.')[1]
        sources, pages = [], []
        expected = [(v, n) for v, a, b in ranges for n in range(a, b + 1)]
        if wid == 'galenus-078':
            expected = [(v, n) for v, n in expected if not (v == 'XVIIA' and 303 <= n <= 479)]
        for num in [tlg] + EXTRA.get(wid, []):
            # Greek 063 ends at IX 533. Latin covers the full work through IX 549.
            lang = 'lat' if num == '063' else 'grc'
            folder = checkout / 'data/tlg0057' / ('tlg' + num)
            for path in sorted(folder.glob(f'*-{lang}*.xml')):
                body = ET.parse(path).find('.//{*}body')
                first = body.find('.//{*}pb').get('n')
                v, _, n = first.partition('.')
                volume, start = expected[len(pages)]
                if VOLUMES.get(v) != volume or n != str(start):
                    continue
                groups, seen = extract(body)
                for group in groups:
                    if len(group['pages']) != 1 or any(len(spans) != 1 for _, spans in group['chapters']):
                        raise ValueError(f'Check missing or cross-volume divisions in {path}')
                sources.append(dict(file=path.name, groups=groups))
                pages.extend(seen)
                break
            else:
                raise ValueError((wid, num, 'edition missing'))
        if pages != expected:
            raise ValueError((wid, len(pages), len(expected), set(expected)-set(pages)))
        out['works'][wid] = dict(pages=ranges, sources=sources)
    if len(out['works']) != 89:
        raise ValueError('Check the catalogue concordance before changing coverage')
    # One line per chapter keeps changes easy to inspect.
    data = json.dumps(out, ensure_ascii=False, indent=1)
    data = re.sub(r'\[\s+"[^"]+",\s+\[\s+\[\s+"[IVXAB]+",\s+\d+,\s+\d+\s+\]\s+\]\s+\]',
                  lambda m: json.dumps(json.loads(m[0])), data)
    (DATA / 'kuhn.json').write_text(data + '\n')


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
