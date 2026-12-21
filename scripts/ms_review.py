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


def reconcile(rows, scans):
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
        match = vision_match(record, readings)
        if match:
            record['vision'] = match
        yield record


def main():
    with AUDIT.open() as f:
        rows = [r for r in csv.DictReader(f) if r['folio']=='unchecked folio']
    if '--refresh' in sys.argv:
        scans = {}
        for r in sorted(rows, key=lambda x:x['metadata']):
            if r['url'] not in scans:
                scans[r['url']] = scan(r)
        if INDEX.exists() and any(v and not scans.get(k) for k,v in json.loads(INDEX.read_text()).items()):
            raise ValueError('Lost scan metadata. Check the manifest cache before replacing the snapshot.')
        INDEX.write_text(json.dumps(scans, indent=1, ensure_ascii=False)+'\n')
    records = list(reconcile(rows, json.loads(INDEX.read_text())))
    records.sort(key=lambda r:(r['verified'], not r['sigla'], not r['conflict'], r['city'], r['shelf'], r['work']))
    print(Counter(r['status'] for r in records))
    print('Verified', sum(r['verified'] for r in records), 'with images', sum('images' in r for r in records))
    with (HERE/'pinakes-review.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow('id work shelf target cotes ranges status same_digital_object canvas_label occurrences check_label verified url verification'.split())
        for r in records:
            writer.writerow([r['id'],r['work'],r['shelf'],r['target'],' | '.join(r['cotes']),
                             ' | '.join(r['ranges']),r['status'],r['linked'],r.get('label',''),
                             r.get('occurrences',''),r['conflict'],r['verified'],r['url'],r['verification']])
    data = json.dumps(dict(records=records, retrieved=b.PK['retrieved']),ensure_ascii=False).replace('<','\\u003c')
    output = b.ROOT/'cache'/'folio-review.html'
    output.parent.mkdir(exist_ok=True)
    template = (HERE/'review.html').read_text()
    for name in ('vendor/openseadragon.min.js', 'vendor/LICENSE.txt', 'aos-reader.js', 'viewer.js', 'observations.js', 'sync.js'):
        template = template.replace('__' + name + '__', (HERE/name).read_text())
    output.write_text(template.replace('__DATA__',data))


if __name__ == '__main__':
    main()
