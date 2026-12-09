# Handoff to the offline part (Part 2)

Chunks of the Cambodian clinical practice guideline (`data/source.pdf`). **Not reviewed by a clinician.** All checks were automatic or by a model.

| File | Content |
|---|---|
| `chunks_v7_256.jsonl` | 1,208 chunks, one JSON object per line (779 text, 258 table, 171 figure) |
| `figures_v3/webp/`, `figures_v5/webp/` | figure images the chunks point to (`figures_v5`: the two p165 text panels) |
| `tables_v5_images/` | pictures of the 5 tables that must be shown as images |
| `guideline_errata.csv` | 36 places where the printed guideline itself looks wrong or inconsistent |
| `MANIFEST.csv` | size and sha256 of every file |

## Chunk fields
| Field | Use |
|---|---|
| `chunk_id` | stable id, `s<section>_<words>_<number>` (same ids as chunks v5 and v6) |
| `type` | `text`, `table` or `figure` |
| `chapter`, `section`, `section_number`, `section_title` | place in the guideline |
| `text` | **what to show** (and to translate). Tables are markdown; figures are a caption |
| `embed_text` | **for search only** (section path + compact text + `search_text`), at most 512 BGE-M3 tokens. Never show it: in it a merged table cell is written once, so other cells can look empty |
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
| `tokens`, `embed_tokens`, `flags` | token counts of `text` / `embed_text`; build notes |

A figure chunk can list two pages when its title or caption is printed on the page before or after the picture; cite the page of the region whose `region_id` equals `figure_id` for the picture itself.

## Merged table cells and continued tables
A cell that spans several columns or rows is written in every position it covers, with a note once per chunk, e.g. `(merged: same for both columns "…" and "…")` or `(merged: same for 9 rows, not all in this part)`.
A continued table starts with `<caption of its first part> (continued)`.
On PDF p411 and p421 the Class and Level cells of the first block have no letter on that page; they are filled with **I** and **B**, printed on the previous page (p410, p420) in the same merged cell, and noted `(merged: continued from the previous page)`.

## p165: reversible causes of cardiac arrest
`s14_cardiopulmonary_arrest_basic_0033` / `_0034` are pictures of two text panels (flag `text_panel_in_image`). `text` holds only the printed headings (typed from the image). **The doses and instructions are only in the picture** (e.g. sodium bicarbonate, alteplase): show the image. `search_text` is unverified OCR, cut at the 512-token limit: a fifth of the OCR words of `_0033` (the hyper-/hypokalemia treatment) and about half of `_0034` (coronary thrombosis, tension pneumothorax and most of what follows "cardiac tamponade") are not searchable. The headings are. This content is not translated by translating `text`.

## Known limits
- No clinician review. The printed guideline has errors of its own (see the errata; the list is not complete).
- **69 table chunks have a `text` longer than 384 tokens (largest 689)**, mostly the endocarditis antibiotic tables, because merged text is repeated. `embed_text` stays within 512. Check the length limit of the translation model.
- Continued tables on p157 (table 3157, no header) and p297 (6043, picture only) have no "(continued)" caption; the p354 table (7129) has none because no title is printed.
- A part that starts inside an endocarditis NVE/PVE group does not repeat the group's introduction sentence. `s46_infectious_endocarditis_0043` is a footnote-only part without a table header; `s04_shock_0025` holds only the "Notes" row below its table.
- **PDF p419 (`s46_infectious_endocarditis_0007`, `_0008`): two lines of the diagnostic criteria are garbled in the PDF page itself** ("3 j ≥4 apart) w w ≥1" and "J w ’"). The chunks show them as printed. Do not answer from them; the same criteria are printed on p409.
- 54 figure chunks have a generic caption ("Figure in section …, page …"). Figure 1671 (p78) has a descriptive box beside it that is not used as caption.
- **Printed words that are in no chunk** (inside a table picture, outside the table box): table titles on p43, p47, p159, p252; notes under the cylinder table p34; abbreviation line p298; and the p252 footnote "SpO2 scale 2 is used for patient with chronic respiratory failure (high PaCO2)". The search for such gaps does not cover words inside a box that no chunk holds.
- 3 figure chunks have no image: `s41_mitral_stenosis_ms_0005` (text is the caption), `s48_constrictive_pericarditis_0002` and `_0004` (a drawn arrow only, flag `decorative_no_content`: do not show or translate them).
- Figure content (flowcharts, ECGs, photos) is only in the picture; `search_text` is unverified OCR.
- Some list bullets are missing from a few captions. One header on p341 reads "Ons et of actio" (clipped in the PDF).
- Text is as printed, including spelling mistakes.
