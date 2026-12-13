# Handoff to the offline part (Part 2)

Chunks of the Cambodian clinical practice guideline (`data/source.pdf`). **Not reviewed by a clinician.** All checks were automatic or by a model.

| File | Content |
|---|---|
| `chunks_v8_256.jsonl` | 1,215 chunks, one JSON object per line (779 text, 259 table, 177 figure) |
| `figures_v3/webp/`, `figures_v5/webp/` | figure images the chunks point to (`figures_v5`: the two p165 text panels) |
| `tables_v5_images/` | pictures of the 5 tables that must be shown as images |
| `guideline_errata.csv` | 38 places where the printed guideline itself looks wrong, inconsistent or damaged |
| `MANIFEST.csv` | size and sha256 of every file |

## Chunk fields
| Field | Use |
|---|---|
| `chunk_id` | stable id, `s<section>_<words>_<number>` (ids as in chunks v7; 2 ids removed, 9 added) |
| `type` | `text`, `table` or `figure` |
| `chapter`, `section`, `section_number`, `section_title` | place in the guideline |
| `text` | **what to show** (and to translate). Tables are markdown; figures are a caption |
| `embed_text` | **for search only** (section path + compact text + `search_text`), at most 512 BGE-M3 tokens including the 2 special tokens. Never show it: in it a merged table cell is written once, so other cells can look empty |
| `search_text` | unverified words from inside figures / image-only tables (OCR, may be wrong). **Never show it or answer from it** |
| `verified` | `reviewed` = checked against the page by a model; `auto` = taken from the PDF text layer or built automatically, not read; `false` = from a picture, unchecked. None means "checked by a clinician" |
| `show_image_only` | if true, show the picture at `image_path`; the print is misaligned, so rows and values must not be paired from text |
| `image_path` | image to show with the chunk, relative to this folder (figures and `show_image_only` tables; otherwise null) |
| `errata_ids` | `E<NN>` = data row NN of `guideline_errata.csv` (E01 = first row after the header). Show a warning; the text is kept as printed |
| `pdf_pages` | 1-based pages of the PDF file |
| `printed_pages` | page numbers printed on those pages (normally PDF page - 13; roman numerals in the front matter) |
| `regions` | `{region_id, page, box:[left,top,right,bottom], type}` for highlighting in the PDF: points, origin at the top left of the page. `overlap_only` = repeated from the previous chunk; `role` = `caption`/`title`; `partial` = only part of the region is in this chunk |
| `region_ids`, `table_id`, `figure_id` | ids of the same objects |
| `words` | text chunks only: `[region_id, page, x0, y0, x1, y1, word]` |
| `parts` | table split in parts: `part`, `of`, `rows`; `header_from` = table that supplies the header of a continued table; `caption_from` = table that supplies the "(continued)" caption |
| `overlap` | sentences repeated from the previous chunk (do not count twice) |
| `split_of` | only on chunks whose search text needed several chunks: id of the first one (see below) |
| `tokens`, `embed_tokens`, `flags` | token counts of `text` / `embed_text`; build notes |

A figure chunk can list two pages when its title or caption is printed on the page before or after the picture; cite the page of the region whose `region_id` equals `figure_id` for the picture itself.

## Merged table cells and continued tables
A cell that spans several columns or rows is written in every position it covers, with a note once per chunk, e.g. `(merged: same for both columns "…" and "…")` or `(merged: same for 9 rows, not all in this part)`.
A continued table starts with `<caption of its first part> (continued)`.
On PDF p411 and p421 the Class and Level cells of the first block have no letter on that page; they are filled with **I** and **B**, printed on the previous page (p410, p420) in the same merged cell, and noted `(merged: continued from the previous page)`.

## Chunks that share one picture (`split_of`, flag `search_split:n_of_m`)
8 pictures have more search text than fits in one `embed_text` (512 tokens), so each is spread over 2 or 3 chunks with the same `image_path` and nothing is cut: 7 figures and 1 image-only table (`s50_cardiovascular_drugs_pregnancy_0008`). Search may return any of them; **show the picture once** (group by `split_of`). Apart from the two p165 panels, the chunks of one group have the same `text`.

## p165: reversible causes of cardiac arrest
Two pictures of text panels: `s14_cardiopulmonary_arrest_basic_0033` + `_0054` (H causes) and `_0034` + `_0055` + `_0056` (T causes). `text` holds only the printed headings of that chunk's blocks (typed from the image). **The doses and instructions are only in the picture** (e.g. sodium bicarbonate, alteplase): show the image. `search_text` is the unverified OCR of those blocks (known errors: "CO," for CO2, "B-Blocker" for β-Blocker, reference marks). This content is not translated by translating `text`.

## Titles and notes taken from pictures
Words printed inside a table picture, outside its grid, were typed from the page images (flag `title_or_note_transcribed_from_image`): table titles on p43, p47, p159 and p252, the footnote on p252, and the notes and source lines under the tables on p34 and p298. (The p34 heading "Cylinder size" is real text and stays in the text chunk before the table, `s02_oxygen_therapy_respiratory_0014`.) They are repeated in every part of a split table. The p252 footnote reads, as printed, "SpO2 scale-2 is used for patient with chronic respiratory failure (high PaCO2)"; p43 words the same rule as "hypercapnic respiratory failure".

## Known limits
- **Several score tables do not carry their own name or all their notes; these are in a neighbouring chunk** of the same section. Show or retrieve neighbouring chunks with a score table. No title in the table chunk: TIMI for STEMI p287 (`s28_acute_coronary_syndrome_0008`, `_0009`; title in `_0006`), qSOFA p252 (`s24_sepsis_septic_shock_0010`; in `_0007`), Wells bands p324 (`s33_pulmonary_embolism_0016`; in `_0015`), Geneva bands p325 (`s33_pulmonary_embolism_0018`; in `_0017`), HEART bands p295 (`s29_acute_coronary_syndrome_0012`; in `_0011`), IMPROVE p405 (`s44_prevention_deep_venous_0006`; title and the 7-point threshold in `_0001`).
- Notes or interpretation lines in another chunk than their table or figure: p43 (SpO2 scale-2 bullet), p44, p80, p81 (ICH 30-day mortality), p261 (CURB-65 score meaning), p296, p304, p327, p386 (Wilkins title), p393.
- The p324 Wells bands for pulmonary embolism overlap as printed ("2 - 6" and "≥ 6") and have no errata row.
- The p409 criteria chunks (`s45_infectious_endocarditis_0007`, `_0008`) show list numbers "1." to "5." that are in the PDF text layer but not visible on the page.
- No clinician review. The printed guideline has errors of its own (see the errata; the list is not complete).
- **70 table chunks have a `text` longer than 384 tokens (largest 689)**, mostly the endocarditis antibiotic tables, because merged text is repeated (and titles or notes added). `embed_text` stays within 512. Check the length limit of the translation model.
- Continued tables on p157 (table 3157, no header) and p297 (6043, picture only) have no "(continued)" caption; the p354 table (7129) has none because no title is printed.
- A part that starts inside an endocarditis NVE/PVE group does not repeat the group's introduction sentence. `s46_infectious_endocarditis_0043` is a footnote-only part without a table header; `s04_shock_0025` holds only the "Notes" row below its table.
- **PDF p419 (`s46_infectious_endocarditis_0007`, `_0008`, errata E37 and E38): two lines of the diagnostic criteria are garbled in the PDF page itself** ("3 j ≥4 apart). w w ≥1" and "J w ’"). The chunks show the stray characters as the page does. Do not answer from them; p409 prints the same criteria.
- 54 figure chunks have a generic caption ("Figure in section …, page …"). Figure 1671 (p78) has a descriptive box beside it that is not used as caption.
- The search for printed words missing from every chunk was made over images and the space outside region boxes; it cannot prove there are none. p4-8 are excluded and were not checked.
- 1 figure chunk has no image: `s41_mitral_stenosis_ms_0005` (its text is the caption).
- Figure content (flowcharts, ECGs, photos) is only in the picture; `search_text` is unverified OCR.
- Some list bullets are missing from a few captions. One header on p341 reads "Ons et of actio" (clipped in the PDF).
- Text is as printed, including spelling mistakes.
