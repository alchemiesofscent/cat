# Changelog

The [GitHub releases](https://github.com/alchemiesofscent/cat/releases) preserve each published snapshot.
See [source corrections](CORRECTIONS.md), [Pinakes checks](PINAKES-CHECK.md) and [sigla for review](SIGLA-CHECK.md). The manuscript data from MediManus are refreshed every week.

## v0.3 series · 21 Dec 2026
Page finder and manuscript review
- Find a work, book, chapter or section by printed page in Kühn or Littré. Open Kühn scans on HathiTrust and Vienna manuscripts in the current ÖNB viewer.
- Review manuscript links against Pinakes and library scans. Compare openings, inspect high-resolution corners and record either a single side or both facing pages.
- Of the 438 links flagged by the audit, four were verified automatically. A further 151 have provisional visual matches. Reviewers can check these separately and export their decisions.

<details>
<summary>Published snapshots and citation details</summary>

For the full set of changes, cite v0.8. Each earlier tag identifies the files published at that stage.

### v0.8 · 21 Dec 2026
Facing pages and visual folio checks
- Confirm a folio whenever the requested side is visible. For example, a spread showing 2v–3r satisfies a request for 2v. To record both sides, choose Other folio and select the two-page spread option. Recording advances to the next witness.
- The Vision matches queue contains 151 provisional matches supported by consecutive scans and Pinakes. In 102 cases the requested recto is visible. In 49 cases the preceding scan shows the recto and the requested verso likely faces the next recto.
- Use Needs a human check to focus on the remaining cases. The full queue still includes every provisional match. No visual suggestion changes a catalogue link or counts as a verified folio.
- Open the Scan menu for high-resolution views of the top and bottom right corners on supported BnF and Vatican scans.

### v0.7 · 21 Dec 2026
Record the folio on an off-target scan
- Other folio saves what is visible and suggests a scan to inspect. Single sides and facing openings use different counts. A suggestion never confirms or changes a catalogue link.
- The private review Site saves observations and decisions to a database. The public page remains local-only. Export JSON and import it on the private page to move existing decisions.
- Review observations under Menu → Witness details. Undoing a subsequent confirmation keeps the original observation.

### v0.6 · 21 Dec 2026
One-step folio review
- Find the requested folio and select its scan. Cat records a confirmation or proposed correction, applies it to untouched duplicate entries for the same scan and folio, and advances. Undo reverses the group.
- The mobile view puts the scan and answer together. Pinakes and editorial notes are in Details. Filters and exports are in Menu.
- The Bamberg library index confirms scan links to 72r, 23r and 93v. Together with the earlier Pinakes and IIIF match, four of the original 438 are now resolved automatically. The catalogue URLs remain unchanged.

### v0.5 · 21 Dec 2026
AoS Reader for folio review
- Browse IIIF manifests by scan or folio, zoom into images and compare candidates against the linked scan. Share a comparison with a permalink.
- Propose a replacement link from the preview pane and record the decision separately. Browser storage and JSON exports remain compatible with v0.4.
- The editorial page stays outside the catalogue navigation. This release leaves the catalogue links and verification counts unchanged.

### v0.4 · 21 Dec 2026
Editorial folio review
- Open the standalone folio review page linked in the release notes. Compare the catalogue with Pinakes, inspect neighbouring scans where available, and export review decisions as JSON or TSV.
- Of 438 unresolved witnesses, 395 matched a Pinakes work and shelfmark and 308 agreed on the start. One linked scan also had a unique, matching folio label and digital object. The remaining 437 stay in the manual queue.
- Five scan labels need particular attention. The tool links to possible alternatives. No manuscript links have been silently changed.

### v0.3 · 21 Dec 2026
Page finder and manuscript links
- Look up a volume and printed page in Kühn or Littré. Results include all matching catalogue works and the books, chapters, aphorisms and sections available in the source texts. Share a result by copying its permanent link.
- The index covers 89 Galen works and 68 Hippocratic works. Seven have work ranges only. Odd Littré pages use the facing Greek page as a guide.
- Open Kühn scans by HathiTrust image sequence and Vienna manuscripts in the current ÖNB viewer.
- Download the manuscript audit from the Manuscripts page. Of 1,073 witnesses reviewed, 95 links changed and 23 without usable direct links were set aside. The audit identifies 438 remaining links whose exact folio still needs checking.

</details>

## v0.2 · 20 Dec 2026
Galen’s works in Kühn’s Opera omnia
- Browse 42 HathiTrust scans covering all 22 volumes and parts, including alternative copies where available.
- Follow printed page ranges for 89 works. The chapter index covers 4,651 divisions in 86 works using Galenus Verbatim. Three works have no chapter divisions in the source.
- Find chapters by volume and printed page, including chapters that share a page. Share direct links to individual chapters or open the first and last pages in HathiTrust.
- The index uses the Latin text for TLG 0057.063 because the Greek file ends at IX 533. XVIIA 303–479 remains unindexed. Page links depend on the viewer’s printed page labels.

## v0.1 · 24 Nov 2026
First public version.
- The catalogue of Greek medical works prepared for the CMG (2019–2020): for each work, the manuscripts with the folio where the text begins and a link to that page of the digitization, early printed editions, modern editions and translations. Errors in the source tables corrected (CORRECTIONS.md).
- Manuscripts and start folios from MediManus, compared with the CMG list and refreshed every week.
- Shelfmarks and links checked against Pinakes; slips corrected (PINAKES-CHECK.md). Dead digitization links moved to the libraries' current viewers. Shelfmarks shown in one house style, without repeating the city.
- Only manuscripts linked at the page where the text begins are shown. Further manuscripts known to Pinakes are linked at the start folio where the viewer names its pages by folio (newer Gallica scans, the Bodleian); a worklist (data/folio_links.csv) holds the rest for entry by hand.
- MediManus search links shortened so that they find the work.
- Sigla of the critical editions, transcribed from the conspectus siglorum of 77 volumes in the CMG viewer; each work shows the sigla of its editions (SIGLA-CHECK.md).
- Dates of composition (Galen chronology tables, Craik for Hippocrates), of the manuscripts (Pinakes, MediManus) and of the authors (Pinakes, Wikipedia, the compiler). Works can be ordered by catalogue, by date, by Kühn (Galen) or Littré (Hippocrates).
- Links to the Greek text of Galen in Galenus Verbatim, to CMG editions in the CMG viewer, and to Arabic translations and summaries in the Digital Corpus for Graeco-Arabic Studies; Galen's commentaries on De alimento and De humoribus, lost in Greek, known through Ibn Riḍwān's notes.
- A filter box on every page and search across the catalogue. Greek in GFS Porson (never italic), Latin and English in Libre Baskerville.
