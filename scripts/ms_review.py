"""Reconcile the v0.3 open audit with Pinakes and prepare a standalone editorial desk."""
import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from urllib.parse import urlparse, parse_qs

import build as b
import openings
from folio_auto import canvases, get_json, label

HERE = b.ROOT / 'editorial'
INDEX = HERE / 'scans.json'
AUDIT = b.ROOT / 'data/ms-audit.csv'


def start(text):
    # A bare leaf means recto in this catalogue. Do not truncate bis, qualifiers or pages.
    m = re.match(r'^0*(\d+)(rv|r|v)?(?=$|[-–,*]|\.{3})', text.strip().lower())
    return (int(m[1]), (m[2] or 'r')[0]) if m else None


def compare(target, ranges):
    if not ranges:
        return 'No witness'
    t = start(target)
    if not t or not any(map(start, ranges)):
        return 'Unclear'
    if any(start(f) == t for f in ranges):
        return 'Same start'
    for f in ranges:
        m = re.fullmatch(r'(\d+[rv]?)[–-]+(\d+[rv]?)\*?', f.strip())
        if m and start(m[1]) < t <= start(m[2]):
            return 'Within range'
    return 'Different start'


def book_id(url):
    m = re.search(r'/12148/(btv\w+)|/view/(MSS_[\w.]+)', url)
    return (m[1] or m[2]) if m else None


@lru_cache(maxsize=3)
def manifest(url):
    return canvases(get_json(url) or {})


def scan(row):
    """Match viewer identifiers to IIIF canvas IDs, never equate a scan number with a leaf."""
    url, source = row['url'], row['metadata']
    if not source or urlparse(source).hostname not in {
        'openapi.bnf.fr', 'digi.vatlib.it', 'api.digitale-sammlungen.de', 'iiif.bodleian.ox.ac.uk'
    }:
        return {}
    pages = manifest(source)
    parts = urlparse(url)
    last = parts.path.strip('/').split('/')[-1]
    if 'gallica' in parts.netloc:
        suffix = '/' + last.split('.')[0] + '/canvas'
    elif 'vatlib' in parts.netloc:
        suffix = '/p' + last
    elif 'bodleian' in parts.netloc:
        suffix = '/' + last + '.json'
    else:
        suffix = '/canvas/' + parse_qs(parts.query).get('page', ['-'])[0]
    idx = next((i for i,c in enumerate(pages) if (c.get('id') or c['@id']).endswith(suffix)), None)
    if idx is None:
        return {}
    def image(c):
        if 'items' in c:
            service = c['items'][0]['items'][0]['body']['service'][0]['id']
        else:
            service = c['images'][0]['resource']['service']['@id']
        return service.rstrip('/') + '/full/1200,/0/default.jpg'
    lab = label(pages[idx])
    def leaf(c):
        m = re.fullmatch(r'(?:fol\. )?(\d+[rv])(?:\.\[.*\])?', label(c))
        return start(m[1]) if m else None
    current = leaf(pages[idx])
    alternatives = []
    target = start(row['start'])
    if target and target != current:
        for j,c in enumerate(pages):
            if leaf(c) != target:
                continue
            if 'vatlib' in parts.netloc:
                dest = url.rsplit('/',1)[0] + '/' + c['@id'].split('/p')[-1]
            elif 'bodleian' in parts.netloc:
                dest = url.rstrip('/').rsplit('/',1)[0] + '/' + c['@id'].split('/')[-1][:-5] + '/'
            else:
                continue
            alternatives.append([j+1, label(c), dest])
    return dict(label=lab, position=idx+1, leaf=current, alternatives=alternatives,
                occurrences=sum(leaf(c) == current for c in pages) if current else 0,
                images=[image(pages[j]) if 0 <= j < len(pages) else ''
                        for j in (idx-1, idx, idx+1)])


def vision_match(record, readings):
    """Triage only. Both observations are visible right-hand rectos on spreads."""
    images = record.get('images')
    if (not images or len(images) != 3 or record['verified'] or record['conflict']
            or not record['linked'] or record['status'] != 'Same start'
            or not re.fullmatch(r'[1-9]\d*[rv]?', record['target'])):
        return None
    pair = readings.get(images[1])
    if not pair or not pair['neighbor_image'] or pair['neighbor_image'] == images[1]:
        return None
    right, other = int(pair['right_recto']), int(pair['neighbor_recto'])
    delta = other - right
    if min(right, other) < 1 or abs(delta) != 1 or images[1 + delta] != pair['neighbor_image']:
        return None
    number, side = start(record['target'])
    if side == 'v':
        # Require the preceding opening to show this leaf's recto.
        if delta != -1 or number != other:
            return None
    elif number != right:
        return None
    return dict(right=right, neighbor=other, step=delta)


def library_match(entry, work, shelf, url, target):
    """Test the exact landing page. A library label says nothing about the incipit."""
    if not entry or (entry['shelf'], entry['url']) != (shelf, url):
        return False
    if 'fragmentWork' in entry:
        return not target and work == entry['fragmentWork']
    if not re.fullmatch(r'[1-9]\d*[rv]?', target):
        return False
    parts = urlparse(url)
    query = parse_qs(parts.query, keep_blank_values=True)
    if parts.hostname == 'www.internetculturale.it':
        selected = query.get('objectIndex')
    elif parts.hostname == 'diglib.hab.de':
        selected = query.get('image')
    elif parts.hostname == 'bibliotheca-laureshamensis-digital.de':
        selected = [parts.path.split('/')[-2]]
    else:
        return False
    expected = target if target.endswith(('r', 'v')) else target+'r'
    return selected == [entry['selector']] and entry['label'] == expected


def review_rows():
    # Keep every historical task ID, including any that now have a replacement.
    # A previously numbered page can also need an independent text check.
    with AUDIT.open() as f:
        return [r for r in csv.DictReader(f) if r['folio'] == 'unchecked folio' or
                b.ORIGINAL_OPENINGS.get(openings.key(r), (None, {}))[1].get('hold')]


def apply_reading(record, reading):
    """Match the exact work, folio and landing image. Text alone never certifies a leaf."""
    if (any(record[k] != reading[k] for k in ('id','work','shelf','target','url')) or
            record.get('images', ['', ''])[1] != reading['image'] or record['verified']
            or record.get('vision') or record.get('workCheck') or record.get('replacement')
            or record['conflict'] or not reading['evidence']):
        raise ValueError('Stale or conflicting reading for ' + record['id'])
    kind, source, note = (reading[k] for k in ('kind', 'source', 'evidence'))
    if kind == 'index':
        # The range starts on this precise canvas even when the pastedowns repeat 1r.
        manifest = record['metadata']
        prefix, page = record['url'].rsplit('/', 1)
        if (not source.startswith(manifest.removesuffix('manifest.json') + 'range/')
                or not manifest.startswith('https://digi.vatlib.it/iiif/')
                or reading['canvas'] != manifest.removesuffix('manifest.json') + f"canvas/p{record['position']:04d}"
                or reading['canvas'] != prefix.replace('/view/', '/iiif/') + '/canvas/p' + page
                or start(record['label']) != start(record['target'])
                or start(note.removeprefix('p. ').split()[0]) != start(record['target'])):
            raise ValueError('Mismatched Vatican range ' + source)
        record.update(verified=True, verification='Vatican structural index',
                      libraryIndex=manifest, heading=note, rangeId=source, numberedPage=note.startswith('p. '))
    elif kind == 'contents':
        if (source != 'https://digi.ub.uni-heidelberg.de/diglit/bav_pal_gr_199'
                or record['shelf'] != 'Vat. Pal. gr. 199'
                or record['url'] != source + '/' + reading['selector']
                or start(note) != start(record['target'])):
            raise ValueError('Mismatched Heidelberg entry')
        record.update(verified=True, verification='Heidelberg contents index',
                      libraryIndex=source, label=note.split()[0], heading=note)
    elif kind in ('opening', 'leaf', 'rectos'):
        if kind == 'rectos' and source not in record['images'][::2]:
            raise ValueError('Neighboring scan changed for ' + record['id'])
        record['vision'] = dict(kind=kind, evidence=note, source=source)
    else:
        raise ValueError('Unknown reading type ' + kind)


def apply_heidelberg(record, evidence):
    """Bind the inspected IIIF leaf to a Heidelberg selector or a named replacement."""
    if (any(record[k] != evidence[k] for k in ('id', 'work', 'shelf', 'target', 'url'))
            or record['verified'] or record['conflict'] or record.get('vision')
            or record.get('workCheck') or not evidence['note']):
        raise ValueError('Conflicting Heidelberg reading for ' + record['id'])
    root = 'https://digi.ub.uni-heidelberg.de'
    shelf = record['shelf'].removeprefix('Vat. ').lower().replace(' ', '')
    slug, selector = record['url'].removeprefix(root + '/diglit/').removesuffix('/image').split('/')
    book = root + '/diglit/' + slug
    dest = record.get('replacement')
    label = evidence['label']
    if (not re.fullmatch(r'[1-9]\d*[rv]', label)
            or start(label) != start(dest['start'] if dest else record['target'])
            or not re.fullmatch(r'\d{4}', selector)
            or evidence['source'] != book and not evidence['source'].startswith(
                root + '/de/bpd/beschreibungen/' + slug + '.html#PPN_Inhalt_')):
        raise ValueError('Mismatched Heidelberg source or leaf for ' + record['id'])
    if slug == 'cpgraec398' and shelf == 'pal.gr.398':
        canvas = root + '/diglit/iiif/' + slug + '/canvas/' + selector
        image = root + '/iiif/2/' + slug + '%3A' + label + '.jpg'
        method = 'Heidelberg IIIF'
    else:
        if slug != 'bav_' + shelf.replace('.', '_'):
            raise ValueError('Wrong Palatini manuscript')
        name = shelf.capitalize()
        if dest:
            if not openings.vatican_copy(record['url'], dest['url']) or dest['note'] != evidence['note']:
                raise ValueError('Wrong Vatican replacement')
            selector = dest['url'].split('/')[-1]
        elif not (evidence['section_link'] == book + '/' + selector or re.fullmatch(
                r'https://doi\.org/10\.11588/diglit\.\d+#' + selector, evidence['section_link'])):
            raise ValueError('Heidelberg index does not point to this leaf')
        canvas = f'https://digi.vatlib.it/iiif/MSS_{name}/canvas/p{selector}'
        image = f'https://digi.vatlib.it/iiifimage/MSS_{name}/{name}_{selector}_fa_{label.zfill(5)}.jp2'
        method = 'Heidelberg index and Vatican IIIF'
    if (evidence['canvas'] != canvas or evidence['image'] != image + '/full/1350,/0/default.jpg'):
        raise ValueError('Mismatched Palatini canvas or image for ' + record['id'])
    record.update(libraryIndex=evidence['source'], libraryImage=evidence['image'],
                  heading=evidence['note'], sectionLink=evidence['section_link'])
    if not dest:
        record.update(verified=True, verification=method, label=label)


def reconcile(rows, scans):
    with (HERE/'heidelberg.csv').open() as f:
        evidence = list(csv.DictReader(f))
    heidelberg = {e['id']:e for e in evidence}
    if len(heidelberg) != len(evidence):
        raise ValueError('Duplicate Heidelberg reading')
    with (HERE/'scan-readings.csv').open() as f:
        entries = list(csv.DictReader(f))
    inspected = {e['id']:e for e in entries}
    if len(inspected) != len(entries):
        raise ValueError('Duplicate scan reading')
    with (HERE/'vision-spreads.csv').open() as f:
        readings = {x['image']: x for x in csv.DictReader(f)}
    b.only_folio_linked()
    works = {w['id']: w for a in b.DATA['authors'] for w in a['works']}
    shelf_index = defaultdict(set)
    for oeuvre in b.PK['oeuvres'].values():
        for x in oeuvre['witnesses']:
            k = b.ms_key(x['city'], x['fonds']+' '+x['cote'])
            if k:
                shelf_index[k].add(x['cote_id'])
    bamberg = {(x['work'], x['shelf'], x['url']): x
               for x in json.loads((HERE/'bamberg.json').read_text())}
    sources = json.loads((HERE/'library-links.json').read_text())['entries']
    by_url = {x['url']: x for x in sources}
    if len(by_url) != len(sources):
        raise ValueError('Duplicate library landing page')
    seen = set()
    for r in rows:
        wid, shelf, target, url = (r[n] for n in ('work','shelfmark','start','url'))
        work = works[wid]
        witness, edit = b.ORIGINAL_OPENINGS.get(openings.key(r), (None, {}))
        if witness is None:
            witness, = [m for m in work['mss'] if (m['shelfmark'],m['start']) == (shelf,target)]
        key = b.ms_key(witness['city'], shelf)
        hits = [x for x in b.PK_BY_WORK[wid] if key and
                b.ms_key(x['city'], x['fonds']+' '+x['cote']) == key]
        ids = sorted({x['cote_id'] for x in hits})
        ranges = [x['folios'] for x in hits]
        status = compare(target, ranges) if len(ids) <= 1 else 'Ambiguous'
        item = scans.get(url, {})
        linked = bool(book_id(url)) and any(book_id(url) == book_id(d['url'])
                    for cid in ids for d in b.PKDIG.get(cid, []))
        verified = bool(status == 'Same start' and linked and item.get('occurrences') == 1
                        and list(start(target)) == item['leaf'])
        verification = 'Pinakes and IIIF' if verified else ''
        source = bamberg.get((wid, shelf, url))
        if source:
            entry = source['entry']
            # The BVB viewer selects a tree node by exact fragment, not by ordinal.
            if (entry['li_attr']['fr'] == urlparse(url).fragment and start(target)
                    and start(entry['text']) == start(target)):
                verified = True
                verification = 'Bamberg structural index'
                item = dict(label=entry['text'], libraryIndex=source['source'],
                            heading=source['path'][-1], leaf=start(target))
        entry = by_url.get(url)
        if not item and library_match(entry, wid, shelf, url, target):
            check = entry.get('workChecks', {}).get(wid)
            verified = not check
            verification = entry['verification'] + (' · check work opening' if check else '')
            item = dict(label=entry['label'], libraryIndex=entry['source'],
                        heading=entry['heading'], leaf=start(target),
                        libraryImage=entry['image'], selector=entry.get('selector'))
            if check:
                item['workCheck'] = check
        other = sorted(shelf_index[key]) if not ids and len(shelf_index[key]) == 1 else []
        lab = item.get('label', '')
        conflict = bool(target and lab and lab != 'NP' and not lab.strip('()').isdigit()
                        and tuple(item.get('leaf') or ()) != start(target))
        sigla = []
        for s in b.SI['by_work'].get(wid, []):
            if key and s['key'] == key and s['status'] != 'indirect':
                sig = s['siglum']
                sigla.append([sig['base'] + sig.get('sup','') + sig.get('sub',''),
                              s['edition'], s['viewer']])
        uid = hashlib.sha256(json.dumps([wid,shelf,target,url]).encode()).hexdigest()[:16]
        assert uid not in seen
        seen.add(uid)
        record = dict(id=uid, work=wid, title=work['title_lat'], city=witness['city'], shelf=shelf,
                   target=target, folios=witness['folios'], url=url, metadata=r['metadata'],
                   cotes=ids, other=other, conflict=conflict, ranges=ranges, status=status, linked=linked, verified=verified, verification=verification,
                   sigla=sigla, **item)
        match = None if edit else vision_match(record, readings)
        if match:
            record['vision'] = match
        if edit:
            record.pop('workCheck', None)
            record.update(verified=False, verification='')
            if edit.get('hold'):
                record['workCheck'] = dict(note=edit['reason'])
            else:
                record['replacement'] = dict(edit['replace'], note=edit['reason'])
        if uid in inspected:
            apply_reading(record, inspected.pop(uid))
        if uid in heidelberg:
            apply_heidelberg(record, heidelberg.pop(uid))
        if edit and edit.get('duplicate'):
            dest = record['replacement']
            existing, = [m for m in works[dest['work']]['mss'] if
                         (m['shelfmark'], m['start']) == (shelf, dest['start'])]
            if 'href="' + dest['url'] + '"' not in b.go(existing):
                raise ValueError('Duplicate destination changed for ' + uid)
        yield record
    if heidelberg:
        raise ValueError(f"Unmatched Heidelberg readings: {sorted(heidelberg)}")
    if inspected:
        raise ValueError(f"Unmatched scan readings: {sorted(inspected)}")


def main():
    rows = review_rows()
    if '--refresh' in sys.argv:
        scans = {}
        for r in sorted(rows, key=lambda x:x['metadata']):
            if r['url'] not in scans:
                scans[r['url']] = scan(r)
        if INDEX.exists() and any(v and not scans.get(k) for k,v in json.loads(INDEX.read_text()).items()):
            raise ValueError('Lost scan metadata. Check the manifest cache before replacing the snapshot.')
        INDEX.write_text(json.dumps(scans, indent=1, ensure_ascii=False)+'\n')
    records = list(reconcile(rows, json.loads(INDEX.read_text())))
    records.sort(key=lambda r:(r['verified'] or 'replacement' in r, not r['sigla'], not r['conflict'], r['city'], r['shelf'], r['work']))
    print(Counter(r['status'] for r in records))
    print('Verified', sum(r['verified'] for r in records), 'with images', sum('images' in r for r in records))
    with (HERE/'pinakes-review.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow('id work shelf target cotes ranges status same_digital_object canvas_label occurrences check_label verified url verification replacement_work replacement_start replacement_url'.split())
        for r in records:
            dest = r.get('replacement', {})
            writer.writerow([r['id'],r['work'],r['shelf'],r['target'],' | '.join(r['cotes']),
                             ' | '.join(r['ranges']),r['status'],r['linked'],r.get('label',''),
                             r.get('occurrences',''),r['conflict'],r['verified'],r['url'],r['verification'],
                             dest.get('work',''),dest.get('start',''),dest.get('url','')])
    data = json.dumps(dict(records=records, retrieved=b.PK['retrieved']),ensure_ascii=False).replace('<','\\u003c')
    output = b.ROOT/'cache'/'folio-review.html'
    output.parent.mkdir(exist_ok=True)
    template = (HERE/'review.html').read_text()
    for name in ('vendor/openseadragon.min.js', 'vendor/LICENSE.txt', 'aos-reader.js', 'viewer.js', 'observations.js', 'sync.js'):
        template = template.replace('__' + name + '__', (HERE/name).read_text())
    output.write_text(template.replace('__DATA__',data))


if __name__ == '__main__':
    main()
