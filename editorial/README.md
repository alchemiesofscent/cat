# Folio review

Open the [editorial page](https://alchemiesofscent.github.io/cat/folio-review.html) or [download the current standalone file](https://github.com/alchemiesofscent/cat/raw/refs/heads/main/docs/folio-review.html) for local use. It is publicly accessible but omitted from site navigation. The file contains the queue. Images and catalogue links
require an internet connection. If a browser blocks local files, serve the file
from its own directory with `python3 -m http.server 8125 --bind 127.0.0.1` and
visit http://127.0.0.1:8125/folio-review.html.

Find the requested folio. Use the arrows to turn scans and tap **This is 72r**
(or the number shown) when you see it. Cat compares the selected scan to
the original link and records a confirmation or a proposed correction.
It reuses the result only for untouched entries with the same city, shelfmark,
scan and folio side. It never extrapolates an offset. **Undo** reverses the last
answer including those related entries. **Skip** leaves an entry open.

The queue puts embedded scans first. For external links open the library and
check the page it lands on. If a different page is correct, paste its URL under
**Menu → Witness details → Notes and manual corrections**. Use **Menu → Witness details** for Pinakes and sigla.
Tap the scan number to jump to a folio, compare scans or copy a permalink.
The arrows move between scans. J/K move between witnesses.

Opening a local copy starts a separate browser session. Export and import JSON to transfer previous decisions.

**Menu → Save and transfer reviews** exports JSON for backup or import
and TSV for spreadsheet review. Decisions stay in browser storage, tied to the
file location or local server. Import merges by ID and prompts before replacing
overlapping decisions. Nothing is published automatically.

## Other folios and private sync

Choose **Other folio** and select **Single page** or **Two-page spread**.
For a spread, enter the left and right sides (for example 1v and 2r) or paste
1v–2r in the first field. Leave an unreadable side blank. You can switch
the suggested layout for wide scans.

**Record folio** saves the reading and moves to the next witness.
If an entered side explicitly matches the requested numbered side and the
scan has a link, this confirms the original or proposes the selected link
as a correction. Existing decisions are preserved. **Undo** reverses the
entire step. An unmatched reading stays open for a later pass.

On returning to a witness, open **Menu → Witness details** to inspect or
remove readings and try a suggested scan. A unique library label takes
precedence. Otherwise Cat counts from the observation, pairing 72v with
73r for an opening. It will only preview scans within the loaded sequence.
Inserted or missing leaves can change the offset. Confirm only after inspection.
Roman numerals and irregular foliation can be recorded without estimating an
offset.

The public GitHub Pages build stores decisions locally. **Menu → Private sync**
opens the separate owner-only Site. On that Site, observations, notes, decisions
and proposed URLs sync to D1. Saved means the server acknowledged the update.
Pending or Retry sync means keep this copy and reconnect. If two devices change
one record, resolve it in Menu. Import the old JSON once to move existing work
from GitHub Pages. New observations are included in JSON and TSV exports.

## Vision triage

Use [Needs a human check](https://alchemiesofscent.github.io/cat/folio-review.html?queue=check)
to set aside strong visual matches. Use [Vision matches](https://alchemiesofscent.github.io/cat/folio-review.html?queue=vision)
to spot-check them. Both are available under **Menu → Search and filter**.
The full manual queue includes both sets. Open **Witness details** to inspect the evidence.
No vision result creates a review, changes a catalogue link or counts as verified.

The first pass used vision on crops of the top and bottom right of the library scans.
The numbers were transcribed before comparison with the requested folios. The follow-up
used a separate reading of a neighboring scan. The two-page layout was checked visually.
The second pass requested higher-resolution IIIF regions directly from the BnF and
Vatican image services. It added 84 pairs to the original 67. To reproduce a crop,
open the **Scan** menu and choose **Top right** or **Bottom right** once the manifest
loads. The links use the current canvas dimensions and the rightmost 39% of its width.
The upper crop covers up to 34% of the height and the lower up to 23%, each capped at
86% of the crop width. Output widths are capped at 1120 and 900 pixels respectively.

The retained readings in vision-spreads.csv are a fixed sample of clear pairs.
The site does not send scans to a model or read new images at runtime.

For vision-spreads.csv the build checks both exact image URLs against the saved IIIF sequence. It requires two
consecutive right-hand folio numbers in the correct order, the same work, start and digital
object in Pinakes, and no conflicting folio label. For a verso the preceding spread must
show its recto. This supports a likely left-hand page, which is weaker evidence than
reading a numbered recto directly. These pairs alone cannot resolve unreadable or conflicting numbers. This tests where a link lands.
The identification of the text itself remains a separate question.

## Checking the text on a scan

[Scan readings](scan-readings.csv) records a second, independent pass. Each entry
is tied to the original witness, URL and, where available, IIIF image. In **Vision
matches**, 91 proposed openings have a heading, first words or other textual
evidence. Seven more have consecutive rectos and four have individual leaf
evidence. The notes give reading aids and normalized Greek parallels, not
diplomatic transcriptions. A text match can identify an opening on an unnumbered
scan. It leaves the leaf designation provisional. None of these 102 suggestions
writes a decision or edits a public link.

For the eight Vatican index matches the recorded IIIF range begins on the linked
canvas. Compare the range ID in the source column with the manifest's structures
and the first canvas in that range. The build checks the captured canvas against
the viewer URL, image and page label. The Barberini 5 entries use page numbers.
Heidelberg's contents index links Galen directly to 0027. The Aetius link was
changed to the index destination 0207. These index checks do not guarantee
image access through the library's browser challenge.

### Heidelberg and the Bibliotheca Palatina

[Heidelberg readings](heidelberg.csv) records the source section, its link and the
inspected image for 21 entries. The image and label describe the destination
after any correction. The first five columns identify the original task.
For 14 original links the Heidelberg index selects the same scan as the
labelled Vatican text leaf. Two more have Heidelberg IIIF labels in Pal. gr. 398.
These checks establish the folio, even where a viewer requires a browser check.
The Agnellus attribution remains open. Both libraries describe the scholia
in Pal. lat. 1090 under Gessius.

Five entries lead to a Vatican viewer with an explicit page ID. For 26v
in Pal. gr. 128 and 48r in Pal. gr. 400 the Heidelberg section starts earlier.
In Pal. gr. 54 the old link selected the index on 103r. In Pal. gr. 157
the heading on 2r identifies the already catalogued Prognosticum commentary.
In Pal. gr. 296 compare [Duffy on S](https://alchemiesofscent.github.io/cmg-viewer/viewer/cmg_11_01_04/?pn=17),
[the fragment list](https://alchemiesofscent.github.io/cmg-viewer/viewer/cmg_11_01_04/?pn=20)
and [fragment 23](https://alchemiesofscent.github.io/cmg-viewer/viewer/cmg_11_01_04/?pn=74)
with [143v](https://digi.vatlib.it/view/MSS_Pal.gr.296/0306). The range
143v–144r covers this quotation alone. Later insertions remain to be mapped.

**Checked links** distinguishes confirmed destinations from editorial replacements.
For replacements it opens the corrected destination and keeps the original in
**Witness details**. The audit ID, Pinakes comparison, and verified column refer
to the original. The replacement columns record the new work, start and URL.
An opening that cannot be located stays in **Needs a human check**. Recording a
folio number on such a scan cannot confirm the text.

## Evidence and rebuilding

Run `python3 scripts/ms_review.py` from the repository root to produce
`cache/folio-review.html` and `editorial/pinakes-review.csv`. The offline build
uses the 438 unchecked rows of the published v0.3 audit, four additional rows
reopened for work identification, the 24 November 2026
Pinakes snapshot and the IIIF evidence in scans.json. Run
`python3 scripts/test_ms_review.py` to test. The optional `--refresh` reads
cached IIIF manifests and fetches missing ones from supported libraries.
No live Pinakes crawl is needed.

Work and shelfmark must match before comparing starts. A bare leaf means
recto. For a witness with several records any matching start counts.
Within range means a simple range includes the target after its first side.
Different start calls for review, particularly for composite works.
No witness means no match in this snapshot. Shelfmark-only suggestions
come from other works and cannot count towards verification.

Pinakes-based automatic verification requires the same start, the same digital object
identified by a BnF ARK or Vatican manuscript ID, and a unique explicit recto
or verso label on the exact linked canvas. False in same_digital_object
means that match was not established. Scan numbers, repeated labels and
unlabelled images cannot establish a leaf. The test verifies the start
link only, without identifying the text or certifying the end folio.
The original audit is retained as a historical baseline.

For three Bamberg entries, bamberg.json preserves the library's structural
index nodes. The library viewer matches the URN fragment to li_attr.fr.
An exact match on work, shelfmark, URL, fragment and the target leaf in the
saved library record resolves these separately from Pinakes. The CSV's
verification column identifies the source.

## Library records and work openings

[Check work openings](https://alchemiesofscent.github.io/cat/folio-review.html?queue=opening)
shows eight unresolved openings. Four were already in the audit queue and four
had passed a folio check. The original scan remains available to compare.
See the [correction log](OPENINGS.md) for all changes, including the eight
resolved Marciana openings.

The dated extract in library-links.json records 54 distinct destinations for 56 entries.
The build requires the exact URL and shelfmark. For Venice the viewer passes objectIndex
unchanged to its zero-based image list. Compare that index with the page's idx and
Carta label in the linked MAG index. The JPEG filename is a separate identifier.
Wolfenbüttel uses the selected image option in the viewer frame. Zwickau uses the
page label for the linked surface. The four unfoliated papyri require a matching
work ID, fragment record and empty folio field. The links to the digitized images
support checking the fragment identity. Berlin P. 11317 R contains parallel recipes,
and P. 21178 contains a quotation. Neither establishes direct transmission of the work.

Of these 56 entries, 46 were resolved by page or fragment evidence, eight were
corrected and two still need an opening in Venice.

## AoS Reader

Enter a scan number or a labelled folio such as 147r. Bare numbers always
mean scans. When the library repeats a folio label, the reader selects its
nearest occurrence. Compare keeps the linked scan on the left (above on
phones) while the other pane moves. Use the candidate buttons to inspect
each occurrence, or enter another number. Drag to pan, pinch or use the
zoom buttons, and choose Fit to reset. Original returns to the catalogue scan.
In Compare mode, use the button below the images to select the second scan. The permalink records the witness and comparison
position without sharing notes or decisions.

The reader loads the full IIIF sequence on demand for the 351 witnesses
with saved image references. If the manifest is unavailable or the linked
image no longer matches, the saved neighbours remain available. Failed tile
loads fall back to a single image. The other 87 entries use library links, including 49 resolved from library records.

The Cat adapter in viewer.js uses the manifest, label and page-entry helpers
in aos-reader.js adapted from the AoS Library Recipe Reader, aos-site
website/recipe-reader-w73 at e7a241ce. CMG attribution is included in the
source. OpenSeadragon 5.0.1 and its license are vendored from that branch.
Run node scripts/test_reader.cjs for offline navigation tests.
