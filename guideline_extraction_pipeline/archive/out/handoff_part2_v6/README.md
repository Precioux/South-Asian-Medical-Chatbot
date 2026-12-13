# Handoff to the offline part (Part 2)

Chunks of the Cambodian clinical practice guideline (`data/source.pdf`). **Not reviewed by a clinician.** All checks were automatic or by a model.

| File | Content |
|---|---|
| `chunks_v6_256.jsonl` | 1,208 chunks, one JSON object per line (779 text, 258 table, 171 figure) |
| `figures_v3/webp/` | figure images the chunks point to |
| `tables_v5_images/` | pictures of the 5 tables that must be shown as images |
| `guideline_errata.csv` | 36 places where the printed guideline itself looks wrong or inconsistent |
| `MANIFEST.csv` | size and sha256 of every file |

## Chunk fields
| Field | Use |
|---|---|
| `chunk_id` | stable id, `s<section>_<words>_<number>` (same ids as chunks v5) |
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

A figure chunk can list two pages when its title is printed on the page before it; cite the page of the region whose `region_id` equals `figure_id` for the picture itself.

## Merged table cells and continued tables
A cell that spans several columns or rows is written in every position it covers, with a note once per chunk, e.g. `(merged: same for both columns "…" and "…")` or `(merged: same for 9 rows, not all in this part)`.
A continued table starts with `<caption of its first part> (continued)`.

## Known limits
- No clinician review. The printed guideline has errors of its own (see the errata; the list is not complete).
- **69 table chunks have a `text` longer than 384 tokens (largest 689)**, mostly the endocarditis antibiotic tables, because merged text is repeated. `embed_text` stays within 512. Check the length limit of the translation model.
- Merged cells that continue across a page break are not joined: the first block of the continued tables on PDF p411 and p421 has empty Class / Level cells.
- Continued tables on p157 (table 3157, no header) and p297 (6043, picture only) have no "(continued)" caption; the p354 table (7129) has none because no title is printed.
- A part that starts inside an endocarditis NVE/PVE group does not repeat the group's introduction sentence. `s46_infectious_endocarditis_0043` is a footnote-only part without a table header; `s04_shock_0025` holds only the "Notes" row below its table.
- 56 figure chunks have a generic caption ("Figure in section …, page …"). Figure 1671 (p78) has a descriptive box beside it that is not used as caption.
- `s14_cardiopulmonary_arrest_basic_0039` (p167) also shows the next heading "Pediatric defibrillation".
- 5 figure chunks have no image (`s14_cardiopulmonary_arrest_basic_0033`, `_0034`, `s41_mitral_stenosis_ms_0005`, `s48_constrictive_pericarditis_0002`, `_0004`). The two p165 ones are text panels with clinical content (reversible causes of arrest) that is **not** in the chunks.
- Figure content (flowcharts, ECGs, photos) is only in the picture; `search_text` is unverified OCR.
- Some list bullets are missing from a few captions. One header on p341 reads "Ons et of actio" (clipped in the PDF).
- Text is as printed, including spelling mistakes.
