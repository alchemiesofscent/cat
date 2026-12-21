"""Extract numbered divisions at printed page breaks from pinned TEI editions."""
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from kuhn import DATA, VOLUMES

XML_ID = '{http://www.w3.org/XML/1998/namespace}id'
# TLG work -> catalogue ordinal(s), in book order for composite editions.
BOOKS = {'006': [5, 15, 6, 16, 17, 18, 19], '016': [21, 54],
         '023': [27, 35, 36, 43], '036': [44, 44, 45]}
PARTS = {'005': 4, '020': 24, '024a': 41, '024b': 42}
# Non-monotone or duplicated breaks in the Greek transcription. Keep the
# catalogue work match but suppress finer claims on the uncertain page.
UNCERTAIN = {'024b': {510}, '036': {184, 232, 234}, '042': {556}}


def divisions(file, greek):
    """Emit the full citation path for each division with actual text on a page."""
    page = None
    seen = {}
    code = file.name.split('.')[1][3:]
    def visit(el, path):
        nonlocal page
        tag = el.tag.split('}')[-1]
        if tag in ('note', 'sic'):
            return
        if tag == 'pb':
            n = el.attrib['n']
            if greek:
                page = int(n.split('.')[-1])
                if code == '024b' and page == 540 and (508 in seen and 512 not in seen):
                    page = None
                if page and (page % 2 or page in UNCERTAIN.get(code, ())):
                    page = None
            else:
                v, p = n.split('.')
                page = (VOLUMES[v], int(p))
            return
        kind = el.get('subtype')
        if kind in ('book', 'chapter', 'aphorism', 'section'):
            number = el.get('n') or el.attrib[XML_ID].split('.')[-1]
            path = path + ((kind, number),)
        def mark(text):
            if page and text and text.strip() and path:
                seen.setdefault(page, {})[path] = None
        mark(el.text)
        for child in el:
            visit(child, path)
            mark(child.tail)
    visit(ET.parse(file).find('.//{*}body'), ())
    return seen


def generate(cts, first):
    def revision(folder):
        return subprocess.check_output(['git', '-C', folder, 'rev-parse', 'HEAD'], text=True).strip()
    kuhn = json.loads((DATA / 'kuhn.json').read_text())
    if revision(cts) != kuhn['revision']:
        raise ValueError('Use the galenus_cts revision in kuhn.json')
    if revision(first) != '7e515cb79f2a3cab7ee9789c27ba7bd08ebb7888':
        raise ValueError('Use the reviewed First1KGreek revision')
    authors = {a['name']: a['works'] for a in json.loads((DATA / 'catalogue.json').read_text())['authors']}
    titles = {w['id']: w['title_lat'] for a in ('Hippocrates', 'Galenus') for w in authors[a]}
    out = {'first1k': revision(first), 'galenus': kuhn['revision'], 'works': {}}
    works = out['works']
    def add(wid, ranges):
        works[wid] = dict(title=titles[wid], pages=ranges, parts=[])
    def record(wid, file, v, p, path):
        d = dict(path)
        key = (wid, file.name, v, d.get('book',''), d.get('chapter',''), d.get('aphorism',''), d.get('section',''))
        groups[key].append(p)

    groups = defaultdict(list)
    for wid,w in kuhn['works'].items():
        add(wid, w['pages'])
        for source in w['sources']:
            f = source['file']
            file = cts / 'data/tlg0057' / f.split('.')[1] / f
            for (v,p), paths in divisions(file, False).items():
                for path in paths:
                    record(wid, file, v, p, path)

    mapping = {}
    for w in authors['Hippocrates']:
        loc = ''.join(t for pr in w['prints'] if pr['name'].startswith('Littr') for t,_ in pr['loc'])
        ranges = [[v,int(a),int(b or a)] for v,a,b in re.findall(r'([IVX]+),\s*(\d+)(?:-+(\d+))?',loc)]
        add(w['id'], ranges)
        for code in re.findall(r'627(\d{3})',''.join(t for t,_ in w['refs']['TLG'])):
            mapping.setdefault(code,int(w['id'][-3:]))
    mapping.update(PARTS)
    for file in sorted((first / 'data/tlg0627').glob('*/*.1st1K-grc1.xml')):
        code = file.name.split('.')[1][3:]
        for p,paths in divisions(file, True).items():
            for path in paths:
                d = dict(path)
                i = BOOKS[code][int(d['book'])-1] if code in BOOKS else mapping[code]
                if code == '055':
                    i = {25:66,26:67,27:68}.get(int(d['chapter']),64)
                wid = f'hippocrates-{i:03}'
                for v,a,b in works[wid]['pages']:
                    if a <= p <= b:
                        record(wid,file,v,p,path)
                        break
    for (wid,f,v,book,ch,aph,sec), pp in groups.items():
        step = 2 if wid.startswith('hippocrates') else 1
        runs = []
        for p in sorted(set(pp)):
            if runs and p == runs[-1][1] + step:
                runs[-1][1] = p
            else:
                runs.append([p,p])
        for a,b in runs:
            works[wid]['parts'].append([v,a,b,f.split('.')[1],book,ch,aph,sec])
    if sum(bool(w['parts']) for w in works.values()) != 150:
        raise ValueError('Unexpected division coverage. Check the source checkouts.')
    return out


if __name__ == '__main__':
    data = generate(*map(Path,sys.argv[1:]))
    (DATA/'passages.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
