# Folio review

Open the [editorial page](https://alchemiesofscent.github.io/cat/folio-review.html) or save its HTML for local use. It is publicly accessible but omitted from site navigation. The file contains the queue. Images and catalogue links
require an internet connection. If a browser blocks local files, serve the file
from its own directory with `python3 -m http.server 8125 --bind 127.0.0.1` and
visit http://127.0.0.1:8125/folio-review.html.

Start with **Check scan label** in the evidence menu. Compare the linked leaf
with its neighbours and the Pinakes cote. Candidate links use library labels
and can include duplicates. Check the original viewer before deciding.
Use J/K to move forward/back and 1/2/3/4 to confirm, correct, mark uncertain
or mark a wrong manuscript. Enter the replacement URL before pressing 2.
If a scan fails to load, use the library viewer. The queue prioritises witnesses
with critical sigla. Search by work ID, title, shelfmark, city or Pinakes cote.

The split view, filters and JSON workflow adapt the extraction-pipeline
transcription review. The shortcuts and TSV decisions follow the Berendes
review tool in edition-workbench. Decisions stay in browser storage, tied to
the file location or local server. **Export JSON** before moving the file or
switching devices. Import merges by ID and prompts before replacing overlapping
decisions. TSV is for reading in a spreadsheet. Neither export edits the public
catalogue. Check corrections before recording them in the catalogue link tables.

## Evidence and rebuilding

Run `python3 scripts/ms_review.py` from the repository root to produce
`cache/folio-review.html` and `editorial/pinakes-review.csv`. The offline build
uses the 438 unchecked rows of the published v0.3 audit, the 24 November 2026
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

Automatic verification requires the same start, the same digital object
identified by a BnF ARK or Vatican manuscript ID, and a unique explicit recto
or verso label on the exact linked canvas. False in same_digital_object
means that match was not established. Scan numbers, repeated labels and
unlabelled images cannot establish a leaf. The test verifies the start
link only, without identifying the text or certifying the end folio.
The original audit is retained as a historical baseline.
