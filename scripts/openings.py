"""Apply inspected work openings after extraction, preserving the original audit keys."""
import json
import re
from pathlib import Path
from urllib.parse import urlsplit


def key(row):
    return tuple(row[k] for k in ('work', 'shelfmark', 'start', 'url'))


def corrections():
    path = Path(__file__).resolve().parents[1] / 'data/corrections.json'
    return json.loads(path.read_text())['openings']


def vatican_copy(url, dest):
    """Allow a Heidelberg Palatini link to move only to the same Vatican manuscript."""
    m = re.fullmatch(r'https://digi\.ub\.uni-heidelberg\.de/diglit/bav_pal_(gr|lat)_(\d+)/\d{4}(?:/image)?', url)
    if not m:
        return False
    prefix = f'https://digi.vatlib.it/view/MSS_Pal.{m[1]}.{m[2]}/'
    return dest.startswith(prefix) and bool(re.fullmatch(r'\d{4}', dest[len(prefix):]))


def apply(catalogue, edits):
    works = {w['id']:w for a in catalogue['authors'] for w in a['works']}
    originals = {}
    pending = []
    # Remove all sources before inserting any destinations. Several moves form cycles.
    for edit in edits:
        wid, shelf, start, url = key(edit)
        witnesses = works[wid]['mss']
        old, = [m for m in witnesses if (m['shelfmark'], m['start'], m['url']) == (shelf, start, url)]
        originals[key(edit)] = (old, edit)
        witnesses.remove(old)
        if edit.get('hold'):
            # No confirmed opening. Preserve the source in the extract and review queue.
            if 'replace' in edit or 'add' in edit:
                raise ValueError('Conflicting actions for ' + wid)
            pending.append((wid, dict(old, url='', corrected=edit['reason'])))
            continue
        for dest in [edit['replace']] + ([edit['add']] if 'add' in edit else []):
            if (not dest['start'] or not dest['folios'].startswith(dest['start'])
                    or (urlsplit(dest['url']).netloc != urlsplit(url).netloc
                        and not vatican_copy(url, dest['url']))):
                raise ValueError('Invalid opening for ' + wid)
            if edit.get('duplicate'):
                # Keep the existing witness and its metadata. Its rendered link is checked in ms_review.
                if 'add' in edit or sum(m['shelfmark'] == shelf and m['start'] == dest['start']
                        and m['folios'] == dest['folios'] for m in works[dest['work']]['mss']) != 1:
                    raise ValueError('Missing or ambiguous duplicate for ' + wid)
                continue
            fields = {k:dest[k] for k in ('start', 'folios', 'url')}
            pending.append((dest['work'], dict(old, **fields, corrected=edit['reason'])))
    for wid, new in pending:
        witnesses = works[wid]['mss']
        if any((m['shelfmark'], m['start']) == (new['shelfmark'], new['start']) for m in witnesses):
            raise ValueError('Duplicate opening for ' + wid)
        witnesses.append(new)
    return originals


def write_log():
    """Regenerate the side-by-side list after editing the opening corrections."""
    root = Path(__file__).resolve().parents[1]
    catalogue = json.loads((root/'data/catalogue.json').read_text())
    titles = {w['id']:w['title_lat'] for a in catalogue['authors'] for w in a['works']}
    lines = [
        '# Work openings checked after extraction', '',
        'Regenerate with `python3 scripts/openings.py`. The build reads the same entries in '
        '[corrections.json](../data/corrections.json). A hold keeps the witness in the source '
        'and review queue while withholding its public link.', '',
        'The comparison uses headings and opening words in the linked images, the catalogue, '
        'Pinakes and the [Greek texts used for the page finder](../README.md). Greek cues are normalized. '
        'The numbers below refer to starts. End references in the catalogue can come from the source '
        'ranges or Pinakes and have not all been checked independently.', '',
        '| Manuscript | Work | Original | Now | Evidence |', '|---|---|---|---|---|']
    for edit in corrections():
        wid, shelf, start, url = key(edit)
        def link(dest):
            title = titles[dest['work']] + ' ' if dest['work'] != wid else ''
            return f"{title}[{dest['start']}]({dest['url']})"
        result = 'On hold' if edit.get('hold') else link(edit['replace'])
        if 'add' in edit:
            result += ' and ' + link(edit['add'])
        lines.append(f"| {shelf} | {titles[wid]} | [{start}]({url}) | {result} | {edit['reason']} |")
    (root/'editorial/OPENINGS.md').write_text('\n'.join(lines) + '\n')


if __name__ == '__main__':
    write_log()
