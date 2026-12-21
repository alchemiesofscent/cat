"""Static Kühn navigation for the Galen author page."""
import json
from html import escape
from pathlib import Path

INDEX = json.loads((Path(__file__).resolve().parents[1] / 'data/kuhn.json').read_text())
VOLUMES = INDEX['volumes']
SCANS = json.loads((Path(__file__).resolve().parents[1] / 'data/kuhn_scans.json').read_text())


def scan_url(volume):
    htid = SCANS[volume][0]
    return next(url for _, url in VOLUMES[volume] if url.endswith('id=' + htid))


def page_url(volume, page):
    for start, end, first_scan in SCANS[volume][1]:
        if start <= page <= end:
            return f'{scan_url(volume)}&seq={first_scan + page - start}'
    raise ValueError(f'No HathiTrust scan for {volume} {page}')


def pages(spans):
    def link(v, n):
        return f'<a href="{escape(page_url(v, n))}">{n}</a>'
    return ' · '.join(f'<span>{v} {link(v, a)}' + (f'–{link(v, b)}' if b != a else '') + '</span>'
                      for v, a, b in spans)


def locator(littre=False, standalone=False):
    options, copies = [], []
    numbers = "1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17A 17B 18A 18B 19 20".split()
    for number, (v, scans) in zip(numbers, VOLUMES.items(), strict=True):
        options.append(f'<option value="{v}" data-number="{number}" data-url="{escape(scan_url(v))}" data-runs="{json.dumps(SCANS[v][1])}">{number} · {v}</option>')
        links = ' · '.join(f'<a href="{escape(url)}">{escape(name)}</a>' for name, url in scans)
        copies.append(f'<div><strong>{v}</strong> {links}</div>')
    selected = 'selected' if littre else ''
    here = '' if standalone else '../'
    heading = '' if standalone else f'<h2><a href="{here}finder.html">Page finder</a></h2>'
    form = f"""<aside id="kuhn">{heading}
<form hidden id="lookup" action="{here}finder.html">
<label>Edition<select name="edition"><option value="kuhn">Galen · Kühn</option>
<option value="littre" {selected}>Hippocrates · Littré</option></select></label>
<label>Volume<select name="volume">{''.join(options)}</select></label>
<label>Printed page<input name="page" type="number" required min="1" placeholder="1"></label>
<button>Find page</button></form>
<noscript>Enable JavaScript for page lookup.</noscript>
<div id="matches" aria-live="polite"></div>"""
    if littre:
        return form + '</aside>'
    return form + f"""<details><summary>All 22 volumes and parts · HathiTrust</summary>
<p>Page links open HathiTrust scans from Princeton for II, IV and VIII and Chicago for the other volumes. <a href="https://catalog.hathitrust.org/Record/008881627">Catalogue record</a></p>
{''.join(copies)}</details></aside>"""


def chapter_label(c):
    if c.startswith('case'):
        return 'Case ' + c[4:]
    return 'Ch. ' + c if c[0].isdigit() else c.capitalize()


def work(wid):
    entry = INDEX['works'].get(wid)
    if not entry:
        return ''
    out = [f'<div class="edition"><div><strong>Kühn</strong> {pages(entry["pages"])}'
           ' <a class="lookup-link" href="#kuhn">Find a page ↑</a></div>']
    count = sum(len(g['chapters']) for s in entry['sources'] for g in s['groups'])
    if not count:
        return out[0] + '<small>Galenus Verbatim gives no chapter divisions.</small></div>'
    out.append(f'<details><summary>Chapter index ({count})</summary>'
               '<small>Use a chapter label for a shareable link. Page numbers open HathiTrust. Ranges include both endpoints.</small>')
    if wid == 'galenus-078':
        out.append(f'<p>{pages([("XVIIA", 303, 479)])} has no chapter data in Galenus Verbatim.</p>')
    for source in entry['sources']:
        f = source['file']
        number = f.split('.')[1]
        lang = 'Latin' if '-lat' in f else 'Greek'
        url = f'https://github.com/galenus-verbatim/galenus_cts/blob/{INDEX["revision"]}/data/tlg0057/{number}/{f}'
        out.append(f'<p class="source"><a href="{url}">Galenus Verbatim · {lang} · TLG 0057.{number[3:]}</a></p>')
        for group in source['groups']:
            book = group['book']
            if book:
                v, start, end = group['pages'][0]
                book_range = f'{v} {start}–{end}' if start != end else f'{v} {start}'
                out.append(f'<details><summary>Book {book} · {book_range}</summary>'
                           f'<p class="source">Book {book} · {pages(group["pages"])}</p>')
            out.append('<div class="chapters">')
            for c, spans in group['chapters']:
                v, a, b = spans[0]
                anchor = f'{wid}-{number}' + (f'-b{book}' if book else '') + f'-c{c}'
                out.append(f'<div id="{anchor}" data-range="{v} {a} {b}">'
                           f'<a href="#{anchor}">{chapter_label(c)}</a> <span>{pages(spans)}</span></div>')
            out.append('</div>')
            if book:
                out.append('</details>')
    return ''.join(out) + '</details></div>'
