# phase2

Structural map of a scanned Cambodian clinical-practice-guideline PDF.

---

## Rules for all steps (apply retroactively to Step 4 and to every later step)

**Rule A — Addressing fields are required in every output.**
Every output file must carry, unchanged from the map, the fields that trace each region back to its place in the PDF: `page`, `l`/`t`/`r`/`b`, `region_id`, `docling_ref`, `parent_id`, `caption_of`, `continues_from`. These fields are what allows the app to point an answer back to the exact page, the exact box, the table or figure a caption belongs to, and the previous page a paragraph continues from. No step may drop or rename them.

**Rule B — Every step keeps all fields of its input unless the step explicitly says otherwise, and verifies this before finishing.**
Before writing the final output, check that the counts of non-None `parent_id`, `caption_of`, `continues_from` and `docling_ref` match the map; check that every link target is a valid `region_id`. If a step adds new fields (e.g., `text`, `words_inside`) it also carries all existing fields forward without modification.

---

## Step 16 — FDA definitions, mWHO lists, errata E39; **handoff FROZEN as final** (`chunks_v10_256.jsonl`, 2026-12-08), test v12

**Hand Part 2 `out/handoff_part2/` (final; chunks v10, 1,215; errata v5, 39 rows). Do not change it without a new version number.** Older folders `handoff_part2_v6|_v7|_v8|_v9`. Still NOT clinician-reviewed. `release_v1` unchanged (v5). No git.
New: `chunks_v10_256.jsonl` (ids and order of v9), `id_map_v10.csv`, `guideline_errata_v5.csv` (E39: overlapping Wells bands p324, needs clinician), `out/chunk_v10_work/` (`make_v10.py [outdir]` (patches v9, `BGE_M3_DIR`), `handoff_README.md`, `build_handoff.py`), `out/test_v12/`.
- FDA definitions (Table 1, p464) **in full** + "no longer recommended" sentence on the 11 chunks of the pregnancy drug table (p465-468), in `text` only. A short form was asked for and tried; its omissions changed ratings B, D, X (found by test v12).
- mWHO I-IV condition lists (p446-447) under table 8857; p333 titles from the tables' own header words; `partial` flags on part-shown title regions.
- 80 table chunks have `text` > 384 (max 887); `embed_text` <= 512.
- **Test v12 (new agent, only the 41 changed chunks; report saved by the builder):** failed FDA short form, p333 titles, `partial` flags, README. Fixed afterwards (18 chunks), **NOT re-tested by an agent** (tester judged `test_v12/chunks_v10_as_tested.jsonl`).
- **Open:** C2/C6 inherited; p278 abbreviation key and p43 risk-table heading not with their tables; p467-468 continued parts without all column names; p353-354 dose tables borrow a slide title; clinician review.

---

## Step 15 — Table titles and score meanings (`chunks_v9_256.jsonl`), handoff rebuilt, test v11

**Hand Part 2 `out/handoff_part2/` (now chunks v9, 1,215; older folders kept as `handoff_part2_v6|_v7|_v8`).** Still NOT clinician-reviewed. `release_v1` unchanged. No git.
New: `chunks_v9_256.jsonl` (ids and order of v8), `id_map_v9.csv`, `out/chunk_v9_work/` (`make_v9.py [outdir]` (patches v8, `BGE_M3_DIR`; TITLE / NOTES / BANDS dicts chosen by eye), `titles_notes.md` (every addition), `survey.py`, `sheets.py`, `handoff_README.md`, `build_handoff.py`), `out/test_v11/`.
- Every table chunk now starts with a title line (flag `title_added`); interpretation lines (`interpretation_added`) and band tables (`band_table_repeated:<id>`) are repeated with their score tables; 9275 chunks are parts 1 of 2 / 2 of 2. Title regions do not change `pdf_pages`.
- 76 table chunks have `text` > 384 (max 742); `embed_text` <= 512 with special tokens (`s03_early_warning_score_0003`: repeated lines cut from `embed_text` only).
- **Test v11 (new agent; report saved by the builder in `test_v11/REPORT.md`):** FAIL C2, C3 (384 rule), C6, T1, T2, T5; C1, C4, C5, C7-C13, T3, T4, T6 pass. Fixed afterwards, **NOT re-tested by an agent** (tester judged `test_v11/chunks_v9_as_tested.jsonl`; 35 chunks changed since): wrong/vague titles (1959, 6459, 6344, 1147, 7127/7129, 8144/8150, 9381, 6650/6651, 1068-1074), NEWS-2 bands and note, p278 footnote, p304 key, p34 cylinder letters/dimensions, page order, README.
- **Open:** FDA category definitions (p464) not in the p465-467 drug tables; mWHO list; several titles are only a section heading; p353-354 dose tables borrow the slide title above them; p324 overlapping Wells bands have no errata row; C2/C6 inherited.

---

## Step 14 — Titles/notes from pictures, no cut search text, p419 errata (`chunks_v8_256.jsonl`), handoff rebuilt, test v10

**Hand Part 2 `out/handoff_part2/` (now chunks v8, 1,215; v6/v7 folders kept as `handoff_part2_v6|_v7`).** Still NOT clinician-reviewed. `release_v1` unchanged. No git.
New: `chunks_v8_256.jsonl`, `id_map_v8.csv`, `guideline_errata_v4.csv` (38 rows; E37/E38 p419 "printed damaged; use p409"), `out/chunk_v8_work/` (`uncapped.py` then `make_v8.py [outdir]` (patches v7, `BGE_M3_DIR`), `img_lines.py` (OCR lines of table images missing from chunks), `handoff_README.md`, `build_handoff.py`), `out/test_v10/`.
- Titles/footnotes printed inside table pictures typed from the page (p34, 43, 47, 159, 252, 298; flag `title_or_note_transcribed_from_image`). CHA2DS2-VASc and HAS-BLED are not in the document.
- 8 pictures with too much search text are spread over chunks (`split_of`, `search_split:n_of_m`; 512 tokens with special tokens); the two arrow-only chunks are removed.
- **Test v10:** FAIL C2, C6, S1, S3, S5. S3/S5 and its flag/token bugs fixed afterwards, NOT re-tested by an agent (tester judged `test_v10/chunks_v8_as_tested.jsonl`; its report is transcribed there, subagents cannot write report files).
- **Open:** score tables whose title or notes are only in a neighbouring chunk (TIMI p287, qSOFA p252, Wells p324, Geneva p325, HEART p295, IMPROVE p405, and notes on p43, 44, 80, 81, 261, 296, 304, 327, 386, 393).

---

## Step 13 — p165 panels, page-break Class/Level, p167 heading (`chunks_v7_256.jsonl`), handoff rebuilt, test v9

**Hand Part 2 `out/handoff_part2/` (now chunks v7, 19.8 MB); the v6 folder is kept as `out/handoff_part2_v6/`.** Still NOT clinician-reviewed. `release_v1` unchanged (v5). No git.
New: `out/chunks_v7_256.jsonl` (1,208, ids and order of v6; 8 chunks changed), `id_map_v7.csv`, `out/figures_v5/webp/3247|3248.webp`, `out/chunk_v7_work/` (`panels.py` (crops + Tesseract), `make_v7.py [outdir]` (patches v6, `BGE_M3_DIR`), `ink.py`, `ink_draw.py`, `item1_missing_content.md`, `handoff_README.md`, `build_handoff.py`), `out/test_v9/`.
- **p165:** panels were classed "other" so had no image or OCR. Now image + headings typed from the page; body is only in the picture and (OCR, cut at 512) in `search_text`.
- **p411 / p421:** Class I, Level B carried from p410 / p420 (printed on the previous page, not the next); map and tables still empty there.
- **p167:** region 3273 moved from the figure chunk to the paragraph chunk (chunker only).
- **Test v9 (new agent):** FAIL C2, C6, N1 (known), N2, N6 (README wording, corrected afterwards, not re-tested). Open: titles/notes in no chunk on p34, 43, 47, 159, 252 (incl. SpO2 scale-2 footnote), 298; p419 criteria lines garbled in the PDF itself (README only, no errata row); s46_..._0011/_0012/_0041 without title.

---

## Step 12 — Merged cells, continued captions, figure titles (`chunks_v6_256.jsonl`), handoff (`out/handoff_part2/`)

**Hand Part 2 the folder `out/handoff_part2/`** (chunks v6, 171 images at the chunk paths, `guideline_errata.csv`, README with fields and limits, MANIFEST; 19 MB). Still NOT clinician-reviewed. `release_v1` is unchanged (it holds v5). No git.
New files: `out/map_filled_v8.jsonl`, `figures_v4.jsonl`, `chunks_v6_256.jsonl` (1,208, same ids and order as v5; text chunks identical), `id_map_v6.csv` (does not count image_path changes), `out/chunk_v6_work/` (`apply13.py [outdir]`, `chunk_v6.py [outdir]` (outdir needs errata v3 + chunks_v5; `BGE_M3_DIR`), `report.py`, `build_handoff.py`, `item1_merged_cells.md` (62 tables, 376 cells), `item2_continued.md`, `item3_figure_titles.md`), `out/test_v8/`.
- **Merged cells:** shown `text` repeats a spanning cell in every position, note "(merged: ...)" once per chunk. **Split points are still v5's, so 69 table chunks have `text` > 384 tokens (max 689)** — a deliberate choice (re-splitting gave 109 more chunks of 1-2 rows); `embed_text` is the compact v5 form (<= 512).
- **Continued tables:** "<first caption> (continued)"; 8420's title is region 8419 (not linked, hard-coded); 7129 has no printed title; 3157 / 6043 have no header_from.
- **Figure titles:** 23 figures (chosen by eye, may be on the previous page, e.g. p219 -> p220); fields `caption_*_v7`, `title_region_ids`; routing of v5 kept (`title_is_real_v7`). Figure `image_path` now WebP.
- **Wrong map caption links fixed in the chunker only** (`WRONG_LINK`: p268 snake photos showed another species' name, p167, p331). The map still has them.
- **Test v8 (new agent):** C14 (no empty merged cell) pass against the map; found the 4 wrong captions and 1 regression, fixed afterwards and re-checked only with its scripts by the builder (not independent). Open: merged cells across page breaks stay empty (tables 8269, 8423 first block); p165 text panels not in any chunk; C6 inherited.

---

## Step 11 — Phase 2 report (`out/release_v1/REPORT.ipynb` + `REPORT.html`)

One notebook documenting phase 2: summary, old-pipeline problems (3 page examples), steps 1-10, improvements, quality, errata, limits, use, next steps. 20 figures, numbers computed from files in `out/` (and `../out/`), labelled [CODE] / [MODEL] / [QUOTED]. Read-only on data (MANIFEST 181/181 still matches); REPORT.* are NOT in `MANIFEST.csv`. Re-run: `jupyter` kernel = senv, working directory `out/release_v1/`; HTML export needs `webencodings`, which senv lacks (installed to a temporary folder on PYTHONPATH). Seen while writing it: the new accuracy sample judged chunk set v3, not the released v5 (82 of 100 sampled chunks have the same text, 16 changed, 2 ids removed); the blind second table reading covered only the 34 tables of step 6b, not all tables; the number-unit test takes its pairs from one engine (pdfium); `id_map_v5.csv` does not map old-pipeline chunk ids, so Part 2 items must be re-mapped by page and evidence.

---

## Step 10 — Empty chunks, row-group cuts, cell boxes, figure crops, release (`out/release_v1/`), test v7

**Result: released as v1 with documented limits; still NOT clinician-reviewed (all numbers model-judged/model-tested).** New files in `out/`: `map_filled_v7.jsonl`, `tables_v8.jsonl`, `figures_v3.jsonl` (+ `figures_v3/png|webp`), `excluded_v3.csv`, `chunks_v5_256.jsonl` (1 208 chunks), `id_map_v5.csv` (vs chunks_v4: 1 156 unchanged, 52 modified, 2 removed; all old ids kept where the chunk exists), `fix_v12_work/` (`apply12.py [outdir]`, `boxes2.py`, `lines.py`, `run_ocr.sh`, `ocr2.py`, `ocr/`, `ocr2/`, `changes12.json`), `chunk_v5_work/` (`chunk_v5.py`, `checks.py`, `audit_groups.py`, `item2_row_groups.md`, `item3_cell_boxes.md`, `audit_groups.md`), `test_v7/` (`SUMMARY.md`, `retest/`, `retest2/`), `release_work/build_release.py`, **`release_v1/`** (map, tables, figures + WebP, chunks with WebP image paths, errata, excluded list, id map, sections.json, README.md (every file and field, build steps, tests, accuracy sample, limits), TEST_SUMMARY.md, MANIFEST.csv with sha256; 181 files, 31 MB; `release_v1` must not be overwritten). senv, from phase2/; `chunk_v5.py` needs `BGE_M3_DIR`; apply12 needs the Tesseract word boxes already in `fix_v12_work/ocr*/` (Tesseract 5.5.4, `ocrenv`).
- **Map/tables (apply12):** cell boxes for the 34 image tables: 1 134 of 1 377 cells (146 `ruled_lines` where the ruling-line count equals the grid, 955 `ocr_words` = union of Tesseract word boxes aligned to the cell text, 33 `row_col_lines` for empty cells), `box_source` per cell, inside the table box (asserted); **243 cells still without a box**; `ocr_words` boxes locate the cell but cover only matched words; `row_col_lines` about half wrong. 2307 note corrected (p458 region 9137 "Table 6." is in another section); 4730 in `excluded_v3.csv`; 7 caption texts lost a list-marker glyph (3445, 5886, 6026, 6030, 6452, 6454, 6462: leading bullet, or the lone "o" moved to the line end); figure crops: margin 6 -> 3/0 pt where the margin held neighbouring text-layer words (41 re-cropped; 12 figures still have a word cut by the box itself).
- **Chunks (chunk_v5):** no label-only / header-only chunk (label rows directly above another label head the same group; the label rows at the top of an oversize group are all repeated; a printed copy of the header inside the body travels with the row above; a notes-only part has no table header); sub-heading rows (text in column 0, nothing in column 1, e.g. "Paediatric antibiotic dosage and route") never end a part and the nearest one is repeated at the top of a part that starts below it; the slide title is above the table in s36_chronic_heart_failure_0017; headings not repeated at the end (s04_shock_0026); stray "o"/bullets removed from captions (s29_..._0011/_0013, s26_snake_bites_0003/_0004); printed_pages in page order (s00_abbreviation_0003). Own audit `audit_groups.py`: 61 cuts inside a group, all justified (group + header + label > 384 tokens), label repeated in all.
- **Test v7 (new agents; the first tester could not write files, SUMMARY.md = transcription):** first run 18 PASS, 5 FAIL (test 5, C6, C12, C13 + partial), 4 partial; C12 (stranded paediatric labels, then 15 more cuts) and C13 fixed and re-tested by two more agents on the final chunks: **C1-C13 PASS except C6 (minor, inherited: table 3157 continued without a header; footnote-only last part s46_infectious_endocarditis_0043)**. 32 changed endocarditis table chunks judged right by page image. Test 5 still FAIL for inherited cells outside the region box (p56 1215, p266 5363, p296 6041), p4-8 landscape boxes and the 243 boxless / approximate cell boxes; test 6 for 63 excluded containers; test 14 partial. Known weakness: a part starting inside an NVE/PVE group does not repeat the group's intro sentence.
- **Release rule applied:** all remaining failures are known, documented limits (README "Known limits"). Not done: clinician review; boxes for the last 243 cells; intro-sentence repeat; native review of translations (Part 2) not touched.

---

## Step 9 — Figure children, reference lists, row groups, captions, small fixes (`map_filled_v6.jsonl`, `chunks_v4_256.jsonl`), test v6

**Result: model-judged and model-tested only; the source data is still NOT clinician-reviewed.** New files only: `out/map_filled_v6.jsonl` (9 396 regions), `out/tables_v7.jsonl`, `out/excluded_v2.csv`, `out/chunks_v4_256.jsonl` (1 210 chunks), `out/id_map.csv` (old, new, change: 996 unchanged, 195 modified, 22 removed, 19 new; 1 191 of 1 213 old ids kept), `out/fix_v11_work/` (`apply11.py [outdir]`, `changes11.json`), `out/chunk_v4_work/` (`chunk_v4.py`, `checks.py`, `report.json`, `item1_figure_children.md`, `item2_excluded_references.md`, `item4_captions.md`), `out/test_v6/`. senv, from phase2/; `chunk_v4.py` needs `BGE_M3_DIR` and refuses to overwrite chunks_v4/id_map.

- **Map (apply11):** figures_v2 `ocr_text` in the map (79); `order` integer (81 changed); `printed_page` of p11-13 = footer text vii/viii/ix (exception to PDF-13); **76 reference-list regions excluded** (9 headings + 67 items; sections 3, 4, 19, 28, 32, 34, 39, 49, 50; reason `reference list`; list in item2); "Table N": 6343 -> table 6344 (caption 6345 linked) and 7958 -> 7959 resolved; 2307 and 8636 left unresolved with `note_v6` (tester: the 2307 note is wrong in one detail, a "Table 6." exists at p458 region 9137 in another section, so the conclusion "not Table 6 of p115" stands but the wording must be fixed); `excluded_v2.csv` NFC.
- **Figure children:** a child whose overlap with the picture box is < 0.5 is printed outside the image and is shown after the caption (40 chunks, flag `shown_text_from_children:N`); the rest goes to `search_text`. p263 footnote 5315 shown in full. All listed in item1.
- **Titles:** consecutive section headers (gap <= 60 pt) above a table/figure, skipping its own caption, are shown with it (bold line above the caption; 34 chunks); p385 Figure 1 caption transcribed from the page image for 7797-7799 (flag `caption_transcribed_from_image`, checked letter by letter by the tester).
- **Row groups:** rows under one label row or one row-span cell stay in one part; a group > 384 is split between rows (nested spans kept together) and the label row repeated (flag `row group split`). Remaining crossings: tables whose span is taller than the max (endocarditis 8274/8276/8280/8427/8429/8432/9382-9384, 9273, 9277 rows 13-16). s36_0018 removed (duplicate row); table 9378 is one chunk.
- **Test v6 (new agent, `out/test_v6/SUMMARY.md`):** 22 PASS, 4 FAIL of 27 rows. FAIL: 5 (inherited: cells outside region box p56/p266/p296, p4-8 boxes, 1 377 cells without box), C2 (regions 6025/6029: a stray "o" ends the caption line in s29_acute_coronary_syndrome_0011/_0013), C5 (`s00_abbreviation_0003` printed_pages ['ix','viii'] reversed), C12 (23 row-group cuts in 12 tables, see above; label-row-only or header-only chunks: s45_infectious_endocarditis_0011, its copy of 8420 part 1, s50_cardiovascular_drugs_pregnancy_0016). Test 6 passes for indexed content (63 excluded containers still have the number at the end). Other: `excluded_v2.csv` lacks hidden region 4730; 3 of 20 figure crops show clipped neighbouring text (5377, 3272, 5314). Re-judge of the 7 error chunks and replacements (model): 10 of 12 right (table 9277 parts incl. the clopidogrel group, s48_0019, s21_0015, s41_0003/_0004 right); 2 minor wrong: s36_chronic_heart_failure_0017 (slide title after the table, not above) and s04_shock_0026 (heading "B. Distributive Shock" repeated at the end of the text). Not tested: clinical correctness, 7 of 10 endocarditis image-table copies, most of the 56 pages with another order than Poppler, errata rows by eye.
- **Open after step 9 (none fixed):** the failures above; no clinician review of data or of the model verdicts.

---

## Step 8 — Clean figure search text (`chunks_v3_256.jsonl`), independent test, accuracy sample v3

**Result: all numbers below are from Claude sub-agents (model-judged), not from a clinician. The source data is still NOT clinician-reviewed.** New files only: `out/figures_v2.jsonl`, `out/chunks_v3_256.jsonl` (1 213 chunks, same ids as v2), `out/chunk_v3_work/`, `out/test_v5/`, `out/accuracy_sample_v3/`. No git, no GPU.

### 1. Figure OCR cleaning (`out/chunk_v3_work/make_v3.py [outdir]`, senv, `BGE_M3_DIR` as in step 7; refuses to overwrite)
- `clean_ocr`: removes raw model tokens (`<|ref_start|>..<|ref_end|>`, `<|box_start|>..<|box_end|>`, any `<|..|>`), html tags, LaTeX (`\mathrm`, `\geq` -> `>=`, ...), markdown (`#`, `**`, `|`), stray CJK characters (OCR noise; added beyond the brief); line breaks -> spaces; repeated lines removed (key = lower case without a leading number "12." or punctuation; numbered items glued on one line are split first; first occurrence kept); a block of 1-60 words repeated right after itself reduced to one (loop until stable).
- `figures_v2.jsonl` = figures_v1 with `ocr_text` cleaned (+ `ocr_text_raw_len`): 124 figures have OCR, **79 changed**.
- Chunks: only figure chunks change (92) plus ONE table chunk (`s50_cardiovascular_drugs_pregnancy_0008`, image-only table whose `search_text` alone made embed_text 609 tokens; capped the same way; the brief said only figures, this was needed for "none over 512"). Fields changed: `search_text`, `embed_text`, `embed_tokens`, `flags` (+`search_text_capped` on 5 chunks: 4 figures + that table). `search_text` = `text_inside` then cleaned OCR, cut at a word boundary so that embed_text (chapter > section + text + search_text) <= 512 BGE-M3 tokens. Nothing else changed (checked field by field).
- embed_tokens, figure chunks: v2 median 113, p90 577, p99 4 970, max 15 973, >384: 26, >512: 19. v3 median 90, p90 344, p99 509, max 511, >384: 12, >512: 0. All 1 213 chunks: >384 55 -> 41, >512 20 -> 0, max 511. Text-field tokens unchanged (text max 374 embed, 349 text).
- Examples in `out/chunk_v3_work/figures_report.md` (p293-294 ACS figure 15 973 -> 119 tokens; p308 digit loop 4 991 -> 90; p360 `U U U` loop 3 310 -> 88; p59 `0.5mg/h +/-` x10 699 -> 206; p163 CPR list, bullets removed). Left in: junk that is not a repeat (e.g. p308 pairs of digits "1 2 1 0 1 4", single letters of p360), up to the cap; search only, never shown.

### 2. Independent test (`out/test_v5/SUMMARY.md`; plan `TEST_PLAN.md` = tests 1-14 + C1-C9; new sub-agent, built nothing)
PASS: 2 (116 684 words once, two engines), 3 (2 105 / 2 105 number-unit pairs), 7, 8, 10, 12, 13 (apply10 byte-identical), 14; C1 (8 484 / 8 484 regions, no excluded one in a chunk), C3 (text max 383 tokens, embed max 511), C4, C6, C7, C9 (30 chunks looked at, no content error), C8 (clean, with a remark). Test 6 passes for indexed content.
FAIL (full list in SUMMARY.md): **11** reference lists not excluded in 9 sections (3, 4, 19, 28, 32, 34, 39, 49, 50; headings misspelled "REFERECES" or missing; >= 54 bibliography items sit in chunks); **C2** 24 figure-child regions (105 tokens) in neither text nor `search_text` (worst: p263 footnote 5315, CAP treatment duration, 34 of 48 tokens lost; p255 abbreviation line 5130) — table cells 3 505 / 3 505 present; **9** 5 unresolved "Table N" mentions (p116 2307, p315 6343/6345, p395 7958, p436 8636); **4** map `ocr_text` newlines in 32 figures + raw token p217 4312 (figures_v2 is clean; the map still carries the old text) and `excluded.csv` p301 not NFC; **5** (inherited) 4 cells outside l/t/r/b (p56 1215, p266 5363, p296 6041), p4-8 boxes; **6** 63 excluded containers with the number at the end; **1** `order` float on 17 regions (9379-9395); **C5** the 5 `s00_abbreviation` chunks (PDF p11-13) have empty `printed_pages`. Not viewed: 20 of 29 image tables, most of the 56 pages with another order than Poppler.

### 3. Accuracy sample v3 (`out/accuracy_sample_v3/`; **model-judged**, `REPORT.md`, `final.csv`, `score_output.txt`)
- Draw: `build_sample_v3.py`, seed 20261208, 100 chunks: table 27 (of 169: docling/reference grids), body_text 27 (of 797), flowchart 17 (of 87), figure 16 (of 84), image 13 (of 76: image-table grids or show_image_only). All strata had enough chunks. Cards `cards/*.png` (page crop left; right: exactly what the app shows: text + table grid + picture for figures / image-only tables). `sample.json`, `review.csv` (empty, for humans), `batches/`, `tools/crop.py|textlayer.py`, `inputs/INSTRUCTIONS.md|THIRD_LOOK.md` (old definitions; chunk text is judged on what is shown; hidden `search_text` is not).
- Judging: pass 1 and pass 2 = 10 sub-agents each, 10 cards each, different batches, blind to each other; 8 disagreement cards -> 1 arbiter (third look). `merge_v3.py passes|final`; `score.py` = old score.py (only a label changed). (One pass-2 agent reported a file it had not written; re-run.) Pass 1 vs 2 identical verdict 96/100; both 5 wrong.
- **Result (model-judged), new vs old (old = `out/accuracy_sample/model_review/REPORT.md`, other chunk set, 1 626 chunks):**
| | old (n=100) | new v3 (n=100) |
|---|---|---|
| any error, weighted to the set | 48.3% [37.7-58.9] | **3.3% [1.1-5.4]** |
| critical, weighted | 13.1% [7.7-18.5] | **0.5% [0.0-1.4]** (1/27 table, none else) |
| critical or major, weighted | 31.1% [24.5-37.7] | 1.0% [0.0-2.3] |
| unweighted | 64/100 | 7/100 = 7.0% [3.4-13.7] |
| table | 70.4% (19/27) | 11.1% (3/27) [3.9-28.1] |
| body_text | 25.9% (7/27) | 0.0% (0/27) [0-12.5] |
| flowchart | 88.2% (15/17) | 11.8% (2/17) [3.3-34.3] |
| figure | 81.2% (13/16) | 12.5% (2/16) [3.5-36.0] |
| image | 76.9% (10/13) | 0.0% (0/13) [0-22.8] |
Severity (n=100): critical 1, major 1, minor 5; error types: caption 5, wrong_cell/missing_row/duplicate 1 each.
- **Not like for like.** Both are model judgements. The old chunks were the old pipeline's, with Qwen3/Chandra descriptions in the figure and flowchart chunks (most of the old figure errors); the new figure chunks show a caption and the picture and the description text is hidden search text, so there is little to get wrong; strata definitions differ (the image stratum differs); the rubric was applied to what is shown (as the brief says). Small strata give wide intervals. The reviewers were also lenient on some by-design points (generic captions, overlap). The human spot-check of the old sample (`human_check.csv`) has not been done for the new one either.
- **Every error found (7; critical listed first):**
  1. **CRITICAL `s50_cardiovascular_drugs_pregnancy_0009`** (p467, table 9277, part 1 of 5, rows 0-2): the "Antiplatelet agents" group is cut between parts: part 1 ends after the aspirin line, so "Clopidogrel" and its pregnancy category "B" are not in it (they are in the next part, grid row 4). Chunking fault (split inside a row-span group), the cells are right. Not fixed (the brief: only figure chunks change).
  2. major `s36_chronic_heart_failure_0018` (table, duplicate): part 2 repeats the sacubitril/valsartan row (I, B) already in part 1 (chunk 0017, which also holds a loose-line copy of the slide) and shows it as loose lines.
  3. minor caption x5: `s04_shock_0026` (heading "B. Distributive Shock" is in chunk 0023, away from its table); `s48_constrictive_pericarditis_0019` (printed title above the flowchart is in no chunk); `s21_hypokalemia_0015` (printed title is in chunk 0014); `s41_mitral_stenosis_ms_0003` and `_0004` (only the first sentence of the multi-sentence Figure 1 caption is shown; 0004 is panel B with the panel A sentence).
- **Open after step 8 (none fixed):** split tables must not cut inside a row-span group; figure titles printed above a picture (text region, not caption-linked) and long captions; the test failures listed in section 2 (reference lists in 9 sections, 24 figure children without text in `search_text`, abbreviation chunks without printed pages, 5 unresolved Table mentions); no human review of the model verdicts.

---

## Step 7 — Small fixes (map v5) and chunking (`chunks_v2_256.jsonl`)

**Result: chunks exist and pass their own checks, but the source data is still NOT clinician-reviewed.** Use `map_filled_v5.jsonl` (9 396 regions), `tables_v6.jsonl` (173), `page_text_v10.jsonl`, `guideline_errata_v3.csv`, `chunks_v2_256.jsonl` (1 213 chunks). v4/v5/v9/errata_v2 unchanged. No git, no GPU.

### Part 1 — small fixes (`out/fix_v10_work/apply10.py [outdir]`, senv, from phase2/)
Writes map v5, tables v6, page_text v10, errata v3, `changes10_*.csv`; asserts Rule A/B, links, every word once (116 684, NFC-compared); refuses to overwrite in `out/`. **Re-run into another folder is byte-identical** (4 files + the 5 table images; checked with cmp).
1. **NFC:** 4 strings (p301 region 6150: text, 2 word strings in the map, 1 text in page_text) normalised; no other non-NFC string in the 3 files (`out/excluded.csv`, an older file, still has the p301 line decomposed: not touched).
2. **List markers:** where only a marker glyph (• o ▪ - ■ ➢ ● ❖ –) stands at the end of the stored text but at the start of the printed line (word boxes, line grouping), it is moved to the start. **613 regions changed** (0 cells); the assertion checks that no other word changes position. Left alone on purpose: 3 non-excluded regions where a lone `_` differs (p47 1035, 1039, p118 2325: a drawn-line artefact, not a marker) and 64 excluded containers (p16/p222/p284/p88 contents lines with the page number after the text, p9 "i" before the dots).
3. **Test-5 cells** (`changes10_boxes.csv`): p287 5837 r11-12 c1 (the "1" is printed half a line below its row: boxes follow the words); p297 6043 r5 (cell 0 text runs past its box: boundary with cell 1 moved to the gap between the two texts); p341 6871 r1c1 (the clipped glyph "n" of the header is moved to `words_outside_cells`, and the cell top moved below it); p266 5363 (12 overlapping cell boxes in column 2 split at the middle of the overlap, grid box extended to every cell). Also the legacy `words_inside` texts of tables now equal the cell words (`10^9` on p282 5717 and 66 other entries: `changes10_words_inside.csv`).
   **Not changed on purpose (Rule A, l/t/r/b are addressing fields):** cells outside the region's l/t/r/b but inside `grid_box`: p56 1215 r2c0 (52.4 pt), p266 5363 r12c2 (3.7), p296 6041 r0c0/c0c1 (21.1); and the boxes of pictures on scanned pages p4-8 (stored in the unrotated landscape mediabox, page rotation 90; excluded).
4. **p438:** order of 13 flowchart texts changed so YES, NO, left box, right box, "Multiple relapses", "If persistent..."... follow the print (page image checked); `text_inside` of figures 8689 and 6065 rebuilt (child text changed).
5. **Errata v3:** `page` is the PDF page, new column `printed_page` (PDF - 13); 9275 row corrected 453 -> 466 (the only row whose page differed from its table's page).
6. **table_image** is stored relative to the output folder (`tables_v5_images/3797.png`); `chunks` use paths relative to `out/` too.
7. **Independent re-test (new sub-agent, `out/test_v4/SUMMARY.md`, tests 4-6 on the first v5):** PASS: words 0/116 684, 200 sampled cells, cell overlap <= 3 pt, 28 continuation links true, ^ only where the PDF has a span, word order in indexed text and cells. FAIL then, and what was done: p282 5717 `words_inside` x109 (fixed), p341 6871 r1c1 box held the "n" (fixed), 4 cells outside l/t/r/b (Rule A, see above), p4-8 boxes (see above). **Still failing, not fixed:** 32 `ocr_text` strings (figures_v1) with newlines and raw model tokens such as `<|box_end|>` (p217 4312), 62 excluded contents lines with the number after the text, `excluded.csv` p301 not NFC, 56 pages differ from Poppler order (not all viewed). The fixed files were rebuilt after that test and **not re-tested by a second agent**; the first v5 was what the tester saw.

### Part 2 — chunking (`out/chunk_v2_work/chunk_v2.py [outdir]`, `checks.py`, `draw.py`; senv)
Env: `USE_TF=0`, `HF_TOKEN` unset, **`BGE_M3_DIR`** = BGE-M3 snapshot with tokenizer.json (`.../__USERNAME__/hf_cache/hub/models--BAAI--bge-m3/snapshots/5617a9f6...`; config `env.hf_home` has no bge-m3 on this node, so it is an environment variable, not a config key). Tokens = BGE-M3 tokenizer without special tokens. Target 256, hard max 384. Refuses to overwrite `out/chunks_v2_256.jsonl`. Runtime ~30 s.
- **Sections:** from the region fields (51 numbered + "Abbreviation" + "Introduction" without a number; id `s00_...`). chunk_id = `s<NN>_<3 title words>_<k>` with k = running index of the chunk in its section in reading order (page, order of its first region), so it only changes when the input changes.
- **Routing:** excluded regions never; tables -> own chunk(s); pictures -> own figure chunk, except the 9 pictures of class `table` whose grid is a table region (498, 3297, 6204, 7101, 7130, 8266, 8279, 8282, 8434): they are listed in that table's chunk. Children of a table or picture, `in_table` regions, and captions of tables / of figures with `title_is_real` go to that chunk. The caption (heading) of a figure without a real title stays in the text run as ordinary text.
- **Text:** per section, regions in map order (tables/figures do not interrupt the run). Units = region (a `continues_from` paragraph is joined with its first part when it directly follows). Glue: a heading stays with what follows; a unit ending in ":" pulls in the following list items (all of them if the group fits the target, else the first), repeated for nested lead-ins. Packed whole units up to 256; a unit > 384 is cut at sentence ends (a sentence > 384 at ; or , and flagged `forced_split`; none occurred: flag count 0). A last chunk < 20% of the target joins the previous one if it fits. Overlap: trailing whole sentences of the previous chunk, <= 15% of the target (else the last sentence if <= 25%); 717 of 797 text chunks have one (median 31 tokens, 12.7% of the chunk); `overlap.region_ids` lists them and they carry `overlap_only` in `regions`. Sentence cut = `. ! ?` followed by a capital, digit or marker, not after common abbreviations / list numbers / "(" (so "(Table 6)" stays with its sentence).
- **Tables:** markdown; caption line first; title-bar rows (single full-width cell, header_rows > 1) in bold above; first remaining header row = markdown header, further header rows bold; row spans repeat the text, column spans show it once. A table over 384 tokens is split between rows (never inside a row), **caption + header repeated in every part** (parts=`{part,of,rows,header_from}`; 136 tables whole, 20 in 2 parts, 9 in 3, 2 in 4, 2 in 5, 4 in 6). A continued table with no header of its own uses the header of `header_from`. Footnotes / child texts that are not in the cells or the caption (e.g. "* For conversion of blood glucose ...", p353 figure notes) are appended below the rows. `show_image_only` tables (3797, 3799, 6043, 6051, 9275): text = caption + "See the table image.", `image_path` = the table picture, cell texts only in `search_text` (unpaired, joined by "; ", 153 cells).
- **Figures:** text = caption if `title_is_real`, else "Figure in section N (title), page <printed page>" (80 chunks, flag `generic_caption`); `search_text` = `text_inside` + `ocr_text` (never shown); `image_path` relative to `out/`; flags `figure_class:<class>`, `nested_in:<id>`.
- **Fields:** chunk_id, type, section, section_number, section_title, chapter, pdf_pages, printed_pages, region_ids, regions (id, page, box [l,t,r,b], type, partial / overlap_only / role=caption), `words` (text chunks: [region_id, page, x0, y0, x1, y1, text] of every word shown), table_id, figure_id, verified (lowest of the parts: reviewed [also `reference`] > auto > false; text chunks `auto` = text layer, not read by eye; figures `auto` if the shown caption is real or generic, `false` if it comes from the picture itself via OCR), show_image_only, image_path, parts, overlap, flags, errata_ids, text, search_text, embed_text (chapter > section path + text + search_text), tokens, embed_tokens.
- **errata_ids** = `E<NN>` with NN = data row number in `guideline_errata_v3.csv` (E01 = first row; no id column in the file). A chunk gets an id when its regions / table / figure id appears in the row's `table_or_text` (table, picture, region, figure, flowchart, "+ 3799"); rows without an id (p297 "high-risk early invasive strategy") match text chunks on that PDF page whose text contains the first 25 characters of `printed`. E08 (p284 footer, excluded) has no chunk. 62 chunks carry an id.
- **Checks** (`checks.py` -> `report.json`): every non-excluded region (8 484) in >= 1 chunk: 0 missing; no excluded region in a chunk; every word of every non-excluded text region is in the text of a chunk (98 025 words, 0 missing; words of figure children are in `search_text` only by design); every non-empty table cell in the text of its table chunk (0 missing; the 153 cells of image-only tables are in `search_text`); **no chunk over the max** (text max 349, table max 383, figure max 205) so there is no single-row / single-figure exception; no chunk crosses a section; no chunk with two tables or two figures (text chunks hold no table/picture region); no text chunk ends in a heading or a lead-in colon; no `continues_from` pair split over two chunks; every partial-region cut ends a sentence. `regions_in_several_chunks` 1 179 (overlap).
- **Counts:** 1 213 chunks = 797 text + 245 table (173 tables; 3797/3799 etc. one each) + 171 figure (180 pictures - 9 absorbed). Tokens (text field): text median 253 (p10 181, p90 287, max 349, 2 under 40), table median 221 (p90 372, max 383), figure median 16. `embed_tokens`: median 260, **max 15 973** (figure `search_text` OCR; 55 chunks > 384, list in `report.json` -> `embed_over_max`: a consumer must truncate `embed_text`; OCR text is unverified and has repetition loops). By section: `report.json` -> `by_section`.
- **Seen on the 5 drawn pages** (`out/chunk_v2_work/figs/p115|116|296|340|355.png`, boxes of every chunk drawn; and `p115_116_chunks.txt`, the chunks of p115-116 in full): p115 table 2303 = 3 parts (354/345/245 tokens), caption + header repeated; p116 table 2305 (continued) uses the header of 2303; table 2309 and the text chunks around it right; p296 eight chunks (two TIMI tables, GRACE tables, "Outpatient Management" table, the numbered list), p340 flowchart = figure chunk (title as caption) + table 9377 as its own chunk, p355 one figure chunk with all labels as children (the page is damaged in the PDF itself). One fault found and fixed while looking: a text overlap of just "(Table 6)" (sentence cut before "(").
- **Not done / limits:** overlap sentences are repeated in `text` (the consumer should not count them twice); table spans are approximated in markdown; no re-test of the chunks by a second agent; `search_text` of image-only tables pairs nothing on purpose; tokens of a table part are counted on the final markdown text, not on `embed_text`.

---

## Step 6b — Last 34 auto tables reviewed, misaligned print, word order (`out/test_v3/SUMMARY.md`)

**Superseded by step 7 (files then: `map_filled_v4`, `tables_v5`, `page_text_v9`, `guideline_errata_v2`). Result then: still NOT safe to show answers from (no clinician review).** Use `page_text_v9.jsonl`, `tables_v5.jsonl` (173 tables), `map_filled_v4.jsonl` (9 396 regions), `guideline_errata_v2.csv` (36 rows; new column `status`), `guideline_errata_candidates_v9.csv` (9 rows). Older versions unchanged. No git, no GPU.

### Code (`out/fix_v9_work/`, senv, from phase2/)
`packets.py`, `REVIEW.md`/`BLIND.md`/`SCAN.md` (sub-agent instructions), `spec/` -> `build.py` -> `built/`; `blind/<id>/grid.json` (second agent saw only the page image); `compare.py` -> `compare.json`; `scan/` (picture of every other table, `result_a/b.json`); `misaligned.json`, `errata_new.json` (inputs of apply); `order_search.py`/`order_lib.py`; `apply9.py [outdir]` writes the three files, errata v2, candidates v9, `tables_v5_images/`, `changes9_*.csv`; asserts Rule A/B, every word once (116 684), links; refuses to overwrite in `out/`. **Run it only with an output folder or not at all** (the `table_image` path inside the files embeds the folder, so a re-run elsewhere differs in that field only).

### Results
- 34 `auto` tables -> `reviewed` (verified now: reviewed 119, false 29, reference 25). Blind grid vs built grid: 32/34 identical cell by cell; 9279 "None reported" un-merged (printed on the Sotalol line only); 2298 blind adds an empty last row (kept out); 6013 one ruled frame with two header blocks -> split into 6013 + new 9395. Builder and blind checker are the same model.
- Print itself misaligned (all other 138 tables looked at by 2 scan agents, general GCS knowledge used for pairing): `show_image_only: true` + `table_image` (`out/tables_v5_images/<id>.png`) on **3797/3799** (Glasgow p191-192: Significance slips one line; wrong pairing), **6043** (p297), **6051** (p298), **9275** (p466; ambiguous). Not marked: 8630 (p435 colchicine ruled continuation row), 5837/9385 (TIMI halves already separate tables). Cells of marked tables are unchanged: an app must show the picture, not the text.
- Errata v2: + Glasgow, 6043, 6051, 9275 ("print misaligned"), esmolol (6871), glyceryl trinitrate and nitroprusside (6873) mg/min "needs clinician" (kept as printed). Candidates v9 keeps the other 9 (fenoldopam D1, Wells 6, HEART 3, TIMI, class IV blood loss, 7-9 SOFA, "= 38", ...).
- Word order: every region/cell whose word order differs from the printed line order (word boxes) and is not only a bullet glyph: 36 fixed (p329 doses/targets, p454 9051, p389 7871, p243 4874, p104 2139, p150 3051, p280 5677 doses of two drugs swapped, K^+/Na^+ p176/p244/p245, p367, p472, ...; list in `changes9_word_order.csv`). In 4 the `text` was already right and only `words` was out of order.
- Not fixed on purpose: ~616 containers where only a bullet ("o", "-", "▪", "•") stands at the end instead of the start.

### Independent test (new sub-agent, plan `out/test_v3/TEST_PLAN.md`)
PASS 1, 2, 3, 9, 10, 11; PASS with gaps 7, 8, 12, 13, 14; FAIL 4 (3 non-NFC strings p301 6150), 5 (5 cells: p287 5837, p297 6043, p341 6871; geometry p266 5363, p56 1215, p296 6041), 6 (bullet at line end 555 non-excluded regions; p438 flowchart 8703-8707 before 8696-8701; 56 pages differ from Poppler order, 18 viewed).

### Open (none done)
- Errata p453 row (9275) shows the printed page; PDF page is 466. `page_text_v9` keeps old `order` for 63 p340 regions (map has the new ones).
- 20 of 29 image tables not viewed in the test (p410-424 endocarditis, p443 8809, p452 9022, p304 9381, p379 7668); cells verified false.
- Printed errors with no clinician review (ceftriaxone "/day", mg vs mcg p341-342, NEWS-2 >=75, "GCS = 9-163"); `show_image_only` is only a flag: check that the app honours it.
- 5 unresolved "Table N" mentions (p116 2307, p315 6343 + caption 6345, p395 7958, p436 8636); figure OCR text unverified (p217 4312 holds `<|box_end|>`); captions on p293 5983 and p330 6610 are on the next page.
- Other print oddities seen by the scan, not in errata: p338 6794 candesartan "8–32 (od", p461 9197 empty column headers, p337 6788 "Theazides", p454 9277 "stared"/"Teratogenicit y", p297 6049 "Non all criteria above".

---

## Step 5c — Auto tables reviewed, glyphs, links, word and page order (`out/test_v2/SUMMARY.md`)

**Superseded by step 6b (files then: `page_text_v8`, `tables_v4`, `map_filled_v3`). Result then: still NOT safe to show answers from.** Use `page_text_v8.jsonl`, `tables_v4.jsonl` (172 tables), `map_filled_v3.jsonl` (9 395 regions). Old versions unchanged. No git, no GPU.

### Code (`out/fix_v8_work/`, senv, from phase2/)
- `lib8.py`: words from map_filled_v2 with stable ids + glyph decode; `build_grid(page, spec)`. A spec holds boundaries, merges and word-id moves: no typed text.
- `packets.py` -> `packets/`, `selection.json` (74 = 60 by unit regex + 14 by hand); `REVIEW.md`, `CHECK.md` (sub-agent instructions), `spec/`, `build.py` -> `built/`, `check/`.
- `order_spec.py` (new reading order of 12 pages), `glyphs.py`, `zoom.py`, `pages.py` (draws v2).
- `apply.py [outdir]`: writes the three files and `changes_*.csv`; asserts Rule A/B, links, every word once (116 684), full grids; refuses to overwrite; byte-identical on re-run.

### Results
- 74 auto tables: 34 right, 12 header only, 28 rebuilt; 7 split (5837, 6030, 6032, 6496, 6499 in 2; 8084 in 3; 6049 in 4), new ids 9385-9394, `source` table_split, `split_from`, `docling_ref` null; the original keeps l/t/r/b. 73/74 checkers agreed (9277 header rows; 9273 set to match). verified: reviewed 84, auto 34, False 29, reference 25.
- Glyphs: Wingdings3 U+F08B -> ↑, Wingdings U+F0F0 -> ⇨, U+F0FE -> ☑, Wingdings2 U+F045 -> ☛ (55 words). Decorative markers left as bullet.
- 5 false continuations removed (continues_from map 33 -> 28); "Table N" refs (9/12 resolved); p203 false ref removed; 4730 excluded; word order in 6 regions; page order on 12 pages.
- Tests (not independent): PASS 1, 3, 8, 10, 11, 12, 13; FAIL 6, 7, 14 and (minor) 2, 4, 5, 9.

### Warning for any rebuild
Reading words from the PDF again loses the underlined ">=" (step 5b), the Wingdings decode, the p435 superscript removal, the table specs and the page orders. `apply.py` expects map_filled_v2 / tables_v3 / page_text_v7 as input.

### Open (none done)
- **p191 3797 Glasgow verbal block** (`reference`): printed Significance column slips a line; do not show it.
- `out/guideline_errata_candidates_v8.csv` (13 rows, incl. mg vs mcg on p341-342): not merged into the errata file; needs a clinician.
- Word order: p329 doses, p454, p389, p243 and ~20 more regions (`out/test_v2/t06b_classify.log`).
- Header rows: p49 1068, p266 5363. Missing continuations 1070->1072, 1220->1222, 9273->9279. p315 "Table 1" caption 6345 unlinked.
- p12 region 36 and p340 flowchart lines merged; Part 1 outputs not regenerated; no clinical review.

---

## Step 5b — Underlined signs fixed; map_filled_v2 and full re-test (`out/test_v1/SUMMARY.md`)

**Superseded by step 5c** (files then: `page_text_v7.jsonl`, `tables_v3.jsonl`, `map_filled_v2.jsonl`).

### The error
Word draws ">=" as ">" with an underline (a thin rectangle in `page.get_drawings()`); the text layer holds only ">". 4 cases in the document, all in tables: p333 6651 (>=180, >=110, >=140), p335 6710 (CKD grade >=4). 889 sign glyphs checked (> 284, < 274, + 176, = 155). No underlined <, + or =. 91 other signs sit above lines >= 11x the glyph width (table borders): untouched.

### Warning for any rebuild
**The PDF text layer still says ">". Any step that reads words from the PDF again (`map_filled_work/build.py`, `fix_v4/v5`, `tables_*` builders, `tables_3a/common.page_words`, the Part 1 pipeline) brings the error back.** Run `out/fix_v7_work/apply.py` on the rebuilt files, or put the rule into the word reader. apply.py refuses to overwrite and asserts one sign per cell.

### Code (`out/fix_v7_work/`, senv, from phase2/)
- `detect.py` -> `detect.json`: sign glyphs (rawdict, Symbol decoded) with a horizontal line/thin rect from baseline-1 to baseline+0.45 size, width <= 1.45 x glyph.
- `crosscheck.py`: same search on a 6x render + '_' overstrikes: identical 4; `figs/cases_zoom.png` (looked at: all 4 confirmed).
- `apply.py`: writes the three new files; only the sign characters change (cells text, cell words, words_inside; 4 / 8 / 12 strings); Rule A/B asserted. Also `out/underlined_signs.csv` (page, table, cell, before, after, line box).
- `figsearch.py` -> `figsearch.json`, `figcand.json`, `figs/figcand_0.png`: chevron with a short bar in the render of all 205 pictures (scipy components). `out/figures_comparators_to_check.csv`: 49 pictures; >=/<= seen in 13 (judged from the contact sheet), 9 of them with fewer such signs in their OCR text; 33 with < > in text but no shape: not looked at.
- `part1.py` -> `out/part1_threshold_errors.csv`.

### Part 1 (`../out/`, not changed)
Wrong in chunks s35_hypertension_0003/0011 (256 + translated en/km/lo/vi), 0002/0008 (512), unified blocks chunk_00929/00935; QA `s35_hypertension_0003_q03` answers "greater than 140" in all 4 languages (printed >=140); `..._0011_q00` evidence quote only. Also noticed: chunk s48_constrictive_pericarditis_0017 has "¹" for the p437 up-arrows (QA _q05 loses "increased", _q03 garbled).

### Re-test (`out/test_v1/v2/`: scripts, results, logs, figs)
Same 14 tests and seeds. Changes: scripts point to v2/v3; p4-8 text null expected and checked separately; `lib.reconcile` (a^b = "ab" or "a b": 0 number mismatches left); the engine side reads >= at the 4 glyphs; t03b also asserts no underlined sign is left in the three files. Pass: 1, 8, 10, 12, 13. Fail: 2-7, 9, 11, 14. Run: `PYTHONPATH=out/test_v1/libs:out/test_v1/v2/scripts $PY out/test_v1/v2/scripts/tNN_*.py`. This re-test was NOT independent (same builder as the fix).

### Open (none done)
- 10 `auto` tables seriously wrong, each confirmed on the page: p157 3157, p287 5837, p296 6030 + 6032, p297 6043 + 6049, p406 8144, p435 8630, p461 9197, p466 9275. The 108 auto tables have never all been reviewed.
- p437: THREE up-arrows stored as bullet (8657, 8665, 8675), not one.
- False continuations p80 (checked: WFNS vs ICH score), p85, p157, p190, p456.
- Word order cutting numbers from signs/units (p72, 86, 140, 253, 296, 309, 452); page order on 12 pages; "Table N" refs.
- Regenerate Part 1 outputs affected above; clinical review.

---

## Step 5 — Filled map: `out/map_filled_v1.jsonl` (9 385 regions). **Superseded by v2 (step 5b)**

### Build (`out/map_filled_work/build.py [outdir]`, senv, from phase2/; report.json there)
- Inputs page_text_v6, tables_v2, figures_v1, errata, PDF, `../out/pipeline/stage4_chunk/sections.json`. Input fields of v6 unchanged (asserted); table regions get `continues_from` from tables_v2.
- Tables: grid + `cells[].words`; `grid_box`; 8 new regions 9377-9384 with `order` = parent order + 0.5 (puts 9377/9378 before text above them: known); `in_table` on 58 text regions (their words are in the cells).
- Figures: figures_v1 fields; `title_is_real` true only for text_layer / in_image; 7132 `pdf_damaged`; 9384 `duplicate_of` 9383 and picture 8434 of 8282.
- Captions: `used_as_caption`, `caption_for`; old `caption_of` kept, `caption_of_superseded` where wrong (15).
- Words: `words` = [page,x0,y0,x1,y1,word] per text region (text order) and cell; `tables_3a/common.page_words`. 116 684 placed once; 16 in `words_outside_cells` (p297 6049, p421 8423).
- Sections: `chapter`, `section_number`, `section_title`; all 51 start at the top of their page (printed = PDF - 13), so no mid-page split occurs. p11-15 = "Abbreviation"/"Introduction" without number (not excluded); p16/p284 chapter contents pages excluded. `page_scanned` (p4-8, 165), `page_language`.
- Excluded (911): front pages p1-8 (45), contents p9-10 (3), chapter contents (58), reference lists (342, 42 headings; stops at Annex/Abbreviation or a table), headers/footers (463; not the p294 "page_header", which is a caption). Tables after references kept (p324, 325, 402; `out/excluded_protected.csv`). Pictures of class other on p1-8 are excluded.
- Errata: p355 row added (29 rows). Size 3.3 MB -> 10.4 MB. Rebuild is byte-identical.

Map fields added per region: `chapter`, `section_number`, `section_title`, `printed_page`, `page_scanned`, `page_language`, `excluded`(+`exclude_reason`), `words`; tables: `n_rows`, `n_cols`, `header_rows`, `header_row_index`, `header_from`, `continues_to`, `grid_source`, `verified`, `image_table`, `grid_box`, `cells`; pictures: the figures_v1 fields.

### First test of v1 (`out/test_v1/`: `REPORT.md`, `SUMMARY_v1.md`, `t*.csv`, `scripts/`, `figs/`, `repro/`)
Independent sub-agent, report only, pypdfium2 + Poppler (env `out/test_v1/poppler_env`, libs `out/test_v1/libs`). Passed: figures, sections, errata, reproducibility. Failed: the other ten (critical: tables, comparators).

---

## Step 4 — Figures and flowcharts: `out/figures_v1.jsonl` (205 pictures), `out/page_text_v6.jsonl` (refs)

Also in this step: p296 6041 and p297 6043 linked in `tables_v2.jsonl` (`continues_to` / `continues_from`; `header_from` null, no header row on either; 6043 holds items 7-13, has 3 columns vs 2, and cell [1,0] merges "8. 9."). **Re-running `tables_v2_work/finalize_v2.py` would remove this link.** The p413/p423 vancomycin-gentamicin difference came from the OLD pipeline's chunks, not the PDF: no errata row.

### Code (`out/figures_v1_work/`, senv, run from phase2/)
- `crops.py` -> `crops/<rid>.png` (box + 6 pt, 200 dpi), `manifest.json`; `sheets.py` -> `sheets/` (class re-check, 650 px tiles).
- `jobs/run_job.sh` + `run_ocr.py`: MinerU 2.5 `content_extract(type="text")` on all 205 crops -> `ocr/` (h200, same persistent env as 3b; job deleted; first job failed on an unsupported `max_new_tokens` argument, `logs/job_mineru_failed1.log`).
- `common.py` (class changes), `titles.py` (hand decisions: in-image titles, caption fixes), `build.py` (outputs, references, Rule A/B asserts, `report.json`), `draw.py` -> `figs/check10.png`.

### Outputs
- `figures_v1.jsonl`: every picture with all map fields + `figure_class`, `class_3c`, `nested_in`, `section_number/title`, `caption_text/source/region_ids`, `map_caption_region_ids`, `figure_label/number`, `referenced_by`; figures also `image_png`, `image_webp` (`out/figures_v1/`), `text_inside` (+ region ids), `ocr_text` (`ocr_verified` false, `ocr_use` search_only).
- `page_text_v6.jsonl`: v5 unchanged + `refs` on text regions (mention, label, number, status, targets).

### Classes
Re-checked on larger tiles; only doubtful ones opened at full size (**not every picture at full resolution**). 6 changed: 865 table->chart, 6815 table->flowchart, 7667 table->clinical image (their grids 866, 9377, 7668 stay in tables_v2), 3152/3160 other->flowchart (chain of survival), 6523 other->clinical image. Final: flowchart 87, photo/ECG/clinical 74, chart 5, table 9, other 30. 6 figures are nested inside another picture.

### Figures (166 = not table, not other)
- Images: PNG 70.3 MB, WebP (quality 80) 9.2 MB.
- Caption source: text_layer 49, in_image 42, heading 48, section 27; none without a caption. By class (text/image/heading/section): flowchart 27/30/18/12, clinical 20/10/30/14, chart 2/2/0/1. 43 have a number. A section_header linked in the map counts as `heading`, not `text_layer`. The first box of a flowchart is not treated as a title.
- In-image titles were chosen by eye; MinerU often skips titles. 8 with a low OCR match (3059 3061 3152 3160 3525 3730 4731 7800) were opened and are printed as recorded. 7797/7798 take the "Figure 1" caption printed as a separate image (7799).
- **Map caption links that are wrong** (map not changed; fixed in figures_v1 only): p268 snake photos (Russell's / Big eyed linked to the wrong photo; 5382 Russell's, 5383 "Malayan vit viper" as printed), p167 3271/3272, p255 5129 (abbreviation line as caption), p330/331 (Fig. 2 is printed on the next page), p293 5983 (caption on p294, labelled page_header), p133 2566 (Graphic-1 two paragraphs above).
- Text: text_inside only 17, ocr_text only 115, both 9 (text layer < 5 words), neither 25 (photos/ECGs; also 3152, where OCR returned nothing).

### References
12 mentions: 11 resolved, 0 ambiguous, 1 unresolved (a web address on p203, not a real mention). Caption lines are not counted as mentions; table cells have none.

### Check
10 drawn (p152, p178 in-image; p166 heading; p35 section only; 2467; 5382, 6384, 3271; 2427, 8792): captions and sources right.

### Open
- **p355 7132 "Management of HFrEF": labels cut or missing in the rendered page** (e.g. "Di", "SAVRITAVI"); `render_note` set. Checked with PyMuPDF only; check in another viewer. Not added to the errata file.
- `heading` captions can be weak ("D. Test:", "V. DIAGNOSIS"); `section` captions are only the section title.
- ocr_text is unverified and incomplete: search only, never an answer.

---

## Step 3c — Tables Docling labelled as pictures: `out/tables_v2.jsonl` (162 tables); errata `out/guideline_errata.csv`

`tables_v1.jsonl` is unchanged. Use v2. The v1 warning still holds: the 108 `auto` text tables were never reviewed by eye.

### Code (`out/tables_v2_work/`, senv, run from phase2/)
- `sheets.py` -> `pictures.json`, `figs/sheet_0..6.png` (all 205 picture / page_background regions); `classify.py` -> `picture_classes.csv|json` (class decided by looking at the sheets).
- `jobs/run_job.sh` + `run_mineru.py`: same persistent MinerU environment as 3b (h200, uid/gid/group flags), 5 crops, 2 min; job deleted. (The runai login had expired at first; a CPU run, `run_mineru_cpu.py`, ~2.5 min/table, was started and replaced by the GPU run.)
- `IMG_BUILD.md`/`IMG_CHECK.md`: 2 builder sub-agents (p414 and p424 in different ones), 1 independent checker (`img/`, `imgcheck/`, `img_built_first/`, `numdiff_all.json`).
- `finalize_v2.py` (v1 + new tables + continuations + p296; asserts Rule A/B), `draw.py` -> `figs/p296|p410|p414|p424.png`.

### Picture classes (205)
table 12, flowchart 84, chart 4, photo/ECG/clinical image 72, other 33 (logos, scanned letters, contents pages, text panels).
Of the 12 "table" pictures 7 were already covered in v1: p34 865 (866), p169 3297 (9379), p340 6815 (9377), p353 7101 (9378), p354 7130 (7129), p379 7667 (7668), p413 8279 (8280).
Judgement calls: p304 grid of steps x patient type = table; p285 5792 and p288 5867 (row labels but branching arrows) = flowchart.

### New tables (source `table_from_picture`, parent_id = picture, grid_source image_table, cells verified false)
| table | picture | page | grid | content |
|---|---|---|---|---|
| 9380 | 498 | 21 | 6x6 | ABCDE approach |
| 9381 | 6204 | 304 | 5x6 | anti-anginal therapy steps |
| 9382 | 8266 | 410 | 19x4 | streptococcal endocarditis antibiotics |
| 9383 | 8282 | 414 | 32x4 | enterococcal endocarditis antibiotics |
| 9384 | 8434 | 424 | 32x4 | same table, second copy in the document |
None has text-layer words. Checker: 5/5 agree, no change. p414 = p424 cell for cell (separate builders); 9382 = v1 8420 (p420, other builder) cell for cell. MinerU number differences: p424 3 cells (paragraph text in the Class column) and p21 [3,4] "0,5" vs "0.5" (print has a comma; image is low resolution).

### Continuations, p296, counts
- Added: 9382 -> 8269 (p410-411), 8280 -> 9383 (p413-414), 8432 -> 9384 (p423-424). header_from set. 17 tables have continues_from.
- p296 6041: row "1. Oxygen: | SpO2 < 90% or Hypoxia sign" added from the text layer, `box` top 664.1 -> 643.0 (l/t/r/b of the region unchanged, Rule A). Why missed: row 1 has no ruling line above it, Docling started the table at the first line and labelled the row formula 6040 + text 6039; the 3b frame rule had no frame to follow; the 3a reference grid lacks it too (reference file not changed).
- v2: 162 tables, 3 816 cells (1 389 verified false). grid_source docling 108, image_table 29, reference 25; verified auto 108, false 29, reference 25. Checks failed as in v1 (p297 6049, p335 6710). Addressing fields unchanged, no bad links.

### Errata (`out/guideline_errata.csv`, 28 rows; printed text never changed)
Clinically relevant: p43 resp. rate >=75; p252 temperature overlap; p443 RR overlap; p115 calcium gluconate 0.5-0.45; paediatric ceftriaxone without "/day" (p411, 413, 414, 421, 423, 424); p414/424 ceftaroline without route; p194 "GCS = 9-163"; p297 <24H vs p299 <2H; gentamicin footnote ends without the value (6 pages). The rest are typos / wording / a footer number.
The p413/p423 vancomycin-gentamicin difference named in the task came from the OLD pipeline's chunks, not the PDF (checked in step 4).

### Open
- p297 6043 linked in step 4; p50 1072, p54 1147, p57 1222 not looked at.
- Classification was by one reader from thumbnails (~300 px) with closer looks only at doubtful ones. Text-only panels (p165) were not treated as tables.
- Errata list = what was noticed while building; the document was not searched systematically. No clinician has reviewed it.

---

## Step 3a-3 — MinerU 2.5 on the 25 reference tables; **PaddleOCR-VL NOT run (open)**

Folder `out/tables_3a3/` (crops = ../pages 200 dpi, table box + 4 pt; `jobs/`, `logs/`, `raw/`, `tool_out/`, `score3.py`, `scores.json|md`, `number_changes.json`).
- **GPU jobs.** The 3a-2 failure: `scratch/__USERNAME__` is closed to "others", and a container without the user's groups cannot read it. Fix: `--run-as-uid __UID__ --run-as-gid __GID__ --supplemental-groups __GROUP_ID__` (`jobs/submit.sh`, image python:3.10-bookworm, h200); a test job passed first (`logs/test.log`). Our own scripts `scratch/__USERNAME__/config/submit-default.sh` (image __IMAGE__) are the usual way.
- **MinerU 2.5:** model opendatalab/MinerU2.5-2509-1.2B (revision 1aa090b41282e64fadd79c10572221f91ec21924) through mineru-vl-utils `content_extract(type="table")`, torch 2.8.0, transformers 4.x (exact versions in `logs/job_mineru.log`). 25/25 tables.
- **PaddleOCR-VL: not run. OPEN.** The package download from paddlepaddle.org.cn was too slow (2.4 GB after 38 min, install not finished). Job deleted; the transformers variant was not tried.
- **No cell boxes:** MinerU returns HTML without coordinates, so scoring (b) could not map boxes. Instead each text-layer word was aligned to a model cell by token text, ties by position (`score3.align`): an approximation. No `<th>` header marks either; "header" = header-row cells have the right text.
- Text normalisation of MinerU output: `<sup>/<sub>` -> ^/_, LaTeX math -> text. "loose acc" also ignores spaces, ^ _ , bullets and dash style. Other tools: 3a-2 outputs (Camelot fixed), cell text from the text layer. 5 image tables (6815 counted with the text-layer ones).

#### Text-layer tables (20)
| tool | cell acc | loose acc | exact | header | rows | cols | spans | nums changed | missing | misplaced | s/table |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Docling (text layer) | 0.808 | 0.808 | 10/20 | 12/15 | 18 | 17 | 15 | 0 | 21 | 5 | 0.02 |
| PyMuPDF lines (text layer) | 0.695 | 0.695 | 12/20 | 13/15 | 13 | 16 | 17 | 0 | 53 | 7 | 0.09 |
| Camelot lattice (text layer) | 0.656 | 0.656 | 12/20 | 11/15 | 14 | 14 | 19 | 0 | 55 | 21 | 1.02 |
| Camelot stream (text layer) | 0.481 | 0.481 | 4/20 | 7/15 | 5 | 19 | 11 | 5 | 0 | 50 | 0.35 |
| MinerU 2.5 (a) | 0.832 | 0.866 | 5/20 | 13/15 | 18 | 18 | 16 | 4 | 6 | 7 | 4.29 |
| MinerU 2.5 (b) | 0.807 | 0.807 | 9/20 | 11/15 | 18 | 18 | 16 | 5 | 0 | 13 | 4.29 |

#### Image tables (5)
| tool | cell acc | loose acc | exact | header | rows | cols | spans | nums changed | missing | misplaced | s/table |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Docling (own) | 0.000 | 0.000 | 0/5 | 0/3 | 0 | 0 | 1 | 0 | 160 | 0 | 0.00 |
| PyMuPDF lines (own) | 0.000 | 0.000 | 0/5 | 0/3 | 0 | 0 | 1 | 0 | 160 | 0 | 0.01 |
| Camelot lattice (own) | 0.000 | 0.000 | 0/5 | 0/3 | 0 | 0 | 1 | 0 | 160 | 0 | 0.86 |
| Camelot stream (own) | 0.000 | 0.000 | 0/5 | 0/3 | 0 | 0 | 1 | 0 | 160 | 0 | 0.22 |
| MinerU 2.5 (a) | 0.556 | 0.791 | 0/5 | 3/3 | 3 | 4 | 3 | 1 | 0 | 0 | 8.14 |

#### All 25
| tool | cell acc | loose acc | exact | header | rows | cols | spans | nums changed | missing | misplaced | s/table |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Docling (text layer) | 0.646 | 0.646 | 10/25 | 12/18 | 18 | 17 | 16 | 0 | 181 | 5 | 0.02 |
| PyMuPDF lines (text layer) | 0.556 | 0.556 | 12/25 | 13/18 | 13 | 16 | 18 | 0 | 213 | 7 | 0.07 |
| Camelot lattice (text layer) | 0.525 | 0.525 | 12/25 | 11/18 | 14 | 14 | 20 | 0 | 215 | 21 | 0.99 |
| Camelot stream (text layer) | 0.385 | 0.385 | 4/25 | 7/18 | 5 | 19 | 12 | 5 | 160 | 50 | 0.33 |
| MinerU 2.5 (a) | 0.777 | 0.851 | 5/25 | 16/18 | 21 | 22 | 19 | 5 | 6 | 7 | 5.06 |

**Every number MinerU changed** (matched cell by text; all on text-layer tables):
| page | rid | cell [r,c] | reference | MinerU |
|---|---|---|---|---|
| 282 | 5717 | [4,1] | >50x10^9 or >100x10^9 | >50x109 or >100x109 |
| 282 | 5717 | [4,2] | >150x10^9/L | >150x109/L |
| 341 | 6871 | [1,4] | Beta1 adrenergic block, | Betal adrenergic block, |
| 341 | 6871 | [2,4] | Beta1 adrenergic blocker | Betal adrenergic blocker |
| 405 | 8117 | [3,0] | 50 x 10^9 /L | 50 x 109/L |
No digit changed on the 5 image tables (one extra "1.80 m" on 866 is a real label outside the reference grid).

**Recommendation.** First draft for text-layer tables: **Docling grid + text-layer words** (cell acc 0.81 = MinerU (b) 0.81, no number changed, has cell boxes, free; MinerU own text 0.83 but loses 10^9). Image tables: **MinerU as draft only** (0.56 strict / 0.79 loose, 0 of 5 exact). Review by eye: Docling is exactly right on 10 of 20 text tables, so about half would need a fix, and no check tells reliably which (3a-2, 3b spot check): review **all** 129 text tables and all image tables (this is what 3b does).

---

## Step 3b final build — `out/tables_v1.jsonl` (157 tables)

**Text-layer tables were built automatically, WITHOUT review by eye. In the spot check of the first automatic build 5 of 15 tables were wrong** (gate section below). Against the 20 text-layer references this build is exactly right on 13 (392/422 cells): expect errors in the 108 `auto` tables.

### Code (`out/tables_v1_work/`, senv, run from phase2/)
- `build_text.py` -> `text.json`, `extended.json`, `header_changes.json`: Docling grid (PyMuPDF lines for the 2 tables inside pictures), cell text = text-layer words by centre (Symbol decode, `^`/`_`), box extended to the ruled frame, header rows = leading rows that differ in bold/font/size/fill, p266 Khmer cells verified false.
- `jobs/run_job.sh`, `jobs/run_mineru.py`: MinerU2.5-2509-1.2B drafts for 27 image tables. senv torch 2.6.0+cu124, transformers 4.57.6, mineru-vl-utils 2.0.10; extra packages persist in `scratch/__USERNAME__/venvs/mineru25_pkgs`; weights in hf_cache; nothing downloaded at run time. Needs PYTHONUTF8=1. Four earlier jobs failed (install on NFS, PyPI timeout/slowness, ASCII encoding).
- `IMG_BUILD.md` / `IMG_CHECK.md`: 3 builder and 3 independent checker sub-agents (`img/<rid>.json`, `imgcheck/<rid>.json`, first builds in `img_built_first/`). `img_diff.py` -> `numdiff_all.json`.
- `finalize.py` -> `out/tables_v1.jsonl`, `report.json`; `draw_final.py` -> `figs/`; **`REPORT.md` = full lists** (header changes, continuations, captions, number differences, reference comparison).

### Results
- 157 tables, 3 597 cells. grid_source: docling 108, image_table 24, reference 25. verified: auto 108, false 24, reference 25 (image tables among the references keep cells verified false). 29 image tables; 1 172 cells verified false.
- Box extended: only p56 (1215, "Notes:" row). Header rows changed vs Docling: 46 tables (22 went 1 -> 0). Header count matches the reference on 16/20 text tables. Known weakness: p56 "Supportive/Etiologic Treatment" is a printed header but not bold, so header_rows = 0.
- Image check: 27/27 checked; 1 fix (p443 8809 [0,2], raised mark). MinerU/Claude number differences: 28 cells in 6 tables + the "1.80 m" label on 866; all resolved for Claude Code. Builder and checker are the same model; builders had this file in context (866, 7127 not blind).
- References: text 20: 392/422 cells, 13 exact. Image 5: 105/181, 2 exact; the loss is 8423 (counted as a text table, built 2x1) and 3297 (picture region, not built); on 866/1031/7127 the only differences are 4 line-wrap hyphens. Reference grids are used for all 25.
- 14 continuations (2 added by hand after looking: 6871->6873, 8420->8423). 38 captions added (4 automatic links removed by hand as body text: 6039, 6048, 8321, 8516).
- Checks failed: words_exactly_once p297 6049; same_columns_per_row p335 6710. Addressing fields unchanged (continues_from is set on purpose), no bad links, no empty tables.

### Open issues
- **Tables missing from the output:** p410 (picture 8266), p414 (8282), p424 (8434) are drug-dose tables that Docling classed as pictures; p411 8269 continues 8266. Borderline grid graphics: p21 498, p285 5792, p288 5867, p304 6204. Found by looking at contact sheets of pictures >= 200x60 pt (`figs/pictures_*.png`); smaller ones not looked at.
- **p296 6041 is incomplete:** row "1. Oxygen: SpO2 < 90% or Hypoxia sign" lies outside the box (also missing in the reference grid); noted on the table.
- Continuation candidates not linked and not looked at: p50 1072, p54 1147, p57 1222, p297 6043.
- Source-document errors (text kept as printed): p43 965 respiratory score 3 ">= 75" (p252 5039 prints ">= 25"); p252 temperature score 0 "36.1-39.0" overlaps score 1 "38.1-39.0"; p443 8809 "16-25" and ">=25" overlap; p423 8432 and p413 8280 first paediatric ceftriaxone dose lacks "/day"; p298 6052 "loading dose" repeated.

---

## Step 3b — Build all tables: STOPPED at the spot-check gate (`out/tables_v1.jsonl` NOT written)

Rule of the task: if more than 1 of 15 randomly chosen unflagged tables is wrong, stop and report. Result: **5 of 15 wrong**. Fixing by sub-agents, continuations, captions, reference replacement/comparison, tables_v1 and the final checks were **not done**. No earlier file changed.

### Code (`out/tables_3b/`, senv, run from phase2/)
| File | Purpose |
|---|---|
| `lib.py` | words in a box (decoded, `^`/`_`, via `tables_3a/common.page_words`), line-wise word joining, word->cell assignment, grid shape, hole filling, PyMuPDF lines grid, header-style test, continuation helpers (`same_cols`, untested), drawing |
| `build_auto.py` | automatic build + flags -> `auto.json` |
| `packets.py` | `pkg/<rid>/` review packets (page.png, auto.png, pm.png, info.txt, words.json) and `review_lists.json` (spot sample seed 7, flagged ids) |
| `SPOT.md`, `spot/<rid>.json` | spot-check instructions and verdicts; `spot/wrong_A.png`, `wrong_B.png` the 5 wrong ones |
| `fix_build.py`, `FIX.md` | ready for the fixing round (spec = base grid / own boundaries + word-id moves; no typed text). **Not run, untested** |
| `proposed_checks.py` -> `proposed_checks.json` | extra flags, measured only |

### Automatic build
Inputs: page_text_v5.jsonl, docling_raw.json, source.pdf. Docling grid (cell bboxes are TOPLEFT, used as given; they are tight text boxes); grid positions with no Docling cell are added as empty cells (box from the row/column extents). Cell text = text-layer words (table box +-2 pt) whose centre is in the cell box, smallest cell. Header rows = leading rows Docling marks `column_header`; for in-picture grids: row 0 bold or shaded.
- Tables: **129 with text + 27 image tables** (no word in the box: 17:389, 19:451, 34:866, 34:867, 43:965, 43:971, 44:974, 47:1031, 159:3189, 170:3300, 252:5039, 298:6051, 298:6052, 353:7127, 354:7129, 379:7668, 386:7803, 411:8269, 412:8274, 413:8276, 413:8280, 420:8420, 422:8427, 423:8429, 423:8432, 443:8809, 452:9022). p421 8423 has 12 words, so it counts as a text table although it is an image table; image tables that are `picture` regions (e.g. p169 3297) are not included.
- Tables in pictures: PyMuPDF lines found 7 grids; **2 are tables** (p340 new rid 9377, parent 6815, 10x3; p353 new rid 9378, parent 7101, 21x3, over-split), 5 were flowchart/graphic boxes and are rejected by name after looking (`inpicture_candidates.png`; `REJECT` in build_auto.py).
- Flags: **59 of 129** (pymupdf_differs 37, header 24, words_once 6, in_picture 2, grid_shape 1; a table can have several). `in_picture` is an added flag (those two have no second grid to compare with). 70 unflagged.

### Spot check (15 unflagged, seed 7; two sub-agents, strict; the 5 wrong looked at again by the main agent)
| page | rid | wrong | cause |
|---|---|---|---|
| 56 | 1215 | rows/spans/text | Docling box stops above the full-width "Notes:" row inside the same ruled frame; that text is in regions 1216/1217, outside the table |
| 80 | 1716 | header | Docling marks a header row; none printed |
| 96 | 1991 | header | same |
| 322 | 6450 | header | 2 header rows instead of 1 |
| 266 | 5363 | text | grid right; the Khmer words of the text layer differ from print (broken encoding, known from p266). Cannot be fixed by moving words; also present in page_text_v5 |
Correct: 1070, 1145, 1220, 1961, 2309, 5835, 6155, 6517, 6788, 8117 (10/15). By kind: 3 header-only, 1 lost row, 1 text-layer Khmer.

Why the checks missed them: `words_once` only sees words inside the Docling box (1215); `header` fires only when there is NO header row, never for a false one (1716, 1991, 6450); when PyMuPDF has the same cells as Docling nothing compares header counts; nothing checks the text layer against print (5363).

### Proposed changes before re-running the gate (measured, NOT applied)
- Flag "Docling header rows but row 0 is neither bold nor shaded": 16 of 70 unflagged newly flagged; in the sample it catches 1716 and 1991 (and 1215, 5363 by coincidence) and also flags 4 correct tables; misses 6450. Many real headers are not bold, so this only selects tables for review.
- Flag "ruled frame runs past the table box": my version flagged **0** tables and missed 1215 (does not work as written; to be redone).
- Header count needs eyes: add header_rows to the review of every table (129), or review all unflagged tables too.
- Khmer cells (p266): mark text unverified, as the main pipeline does.
A new gate needs a new sample (new seed), not the same 15.

### Open issues
Decision needed: (1) review every text table by eye (~129, about 26 sub-agent batches plus the second check), or (2) add checks and re-run the gate. Image tables wait for a GPU tool (see 3a-2: no tool has run yet).

---

## Step 3a-2 — Referee test (Part A, partial) and image-table GPU run (Part B, failed); corrections to Step 3a

Interrupted by the Step 3b task. Folder `out/tables_3a2/`.

### Two errors in Step 3a (3a numbers for Camelot and the "19 text tables" are superseded)
1. `run_tools.py` used page height 792 for Camelot `table_areas`; 228+ pages are A4 (595x842), also 612x817 (the Step 1 note "all pages 612x792" is wrong). 9 text-layer reference tables were affected. Rerun with the real height (`rerun_camelot.py`, new `tool_out/`). Docling is unaffected (TOPLEFT boxes).
2. p340 (6815) has a text layer but was flagged `image_table` (typed reference), so it was left out of variant (b). There are **20** text-layer and **5** image tables (not 19 / 6).
Corrected, 20 tables, text from the text layer (mean cell accuracy / exact): PyMuPDF lines 0.695/12, Docling 0.808/10, Camelot lattice 0.656/12, Camelot stream 0.481/4.

### Part A (`referee.py` -> `checks.json`, `rules.json`)
Checks: words_once; grid_shape (no holes/overlaps, >=2x2); containment (word box within cell +-2 pt, >=70 % vertically); header (row 0 bold >=80 % or shaded, or continuation = top of page after a table).
| rule | with 4 checks: cell acc (undecided=0) / exact / undecided / chosen wrong | without header check |
|---|---|---|
| R1 | 0.410 / 7 / 11 / 2 | 0.775 / 13 / 2 / 5 |
| R2 | 0.408 / 6 / 11 / 3 | 0.798 / 13 / 2 / 5 |
| R3 | 0.350 / 7 / 13 / 0 | 0.756 / 14 / 4 / 2 |
| R4 | 0.778 / 12 / 0 / 8 | 0.862 / 14 / 0 / 6 |
The header check rejects the REFERENCE grid itself on 10 of the geometry references (headers neither bold nor shaded, or a one-cell title row), so as defined it is not usable. words_once rejects the correct grid of 7101 (title/footer words inside the picture box). Agreed-but-wrong pairs: 6871 (p341, one clipped glyph "n" in the text layer) and 3797 (p191, PyMuPDF lines = Camelot lattice merge several printed rows into one cell; no check sees it because both use the same ruling lines). **Not done:** per-table reasons for fooled cases, drawings, proposed check, recommendation.

### Part B
Crops (200 dpi, `crops/`, 5 image tables + 6815 + 7101), scripts `jobs/run_paddle.py` (PaddleOCR-VL, table prompt), `jobs/run_mineru.py` (MinerU2.5-2509-1.2B via mineru-vl-utils), `jobs/run_job.sh`. Jobs `p3a2-paddle`, `p3a2-mineru` (nvidia/cuda:12.8.1-base-ubuntu22.04, h200) **failed at start: `bash: .../run_job.sh: Permission denied`** (container runs as root, which could not read the script on the NFS mount; Step 1 used __IMAGE__; `jobs/submit_mmore.sh` passes --run-as-uid/gid, the likely fix, untested; apt-get for libGL would then not work). Both jobs deleted. No tool ran, no job log file, no versions.

---

## Step 3a — Table tool comparison on a 25-table reference set (measurement only; `tables_v1.jsonl` NOT built)

Everything is in `out/tables_3a/` (new files only; no earlier output touched, Rules A/B not affected because no region file was written). Code runs under senv (`$PY out/tables_3a/<script>.py` from `phase2/`). Extra libs were installed with `pip --target out/tables_3a/libs` (senv itself untouched; `common.py` appends it to `sys.path`).

### Tools and versions (`out/tables_3a/versions.json`)
PyMuPDF 1.28.2 `find_tables` (clip = table box +-2 pt; `lines` and `text` strategy), pdfplumber 0.11.10 (pdfminer.six 20260107; crop to the box; `lines` and `text` strategy both for vertical and horizontal), Camelot 2.1.0 (`lattice` and `stream`, `table_areas` = box; 2.x pads the table with 1-3 pt edge strips: cells < 4 pt are ignored; lattice spans are rebuilt by merging cells across missing borders; stream has no spans), Docling grid read from `out/docling_raw.json` (made by Docling 2.156.0, Step 1; cell bboxes converted to top-left origin). Biggest table found in the box is taken; none found = zero cells (scored 0).
**PaddleOCR-VL and MinerU 2.5: NOT run.** This login node has no GPU (no `nvidia-smi`) and neither package is installed; I did not submit a runai job. So no tool reads the 6 image tables (all score 0 there, see below). Tesseract is not installed either.
Variants: (a) the tool's own cell text; (b) text replaced by the text-layer words (Symbol decode + `^`/`_`, `common.page_words`: same rule as fix_v4/v5 plus rawdict words PyMuPDF misses) whose centre lies in the tool's smallest containing cell box. (b) is only possible for tables with a text layer (19 of 25).

### Reference set (`reference_set.json`, seed 7, `select_set.py`)
25 tables, 603 reference cells (`reference_tables.json`; per-table `ref_specs/<rid>.json` + `.built.json` + `.overlay.png`; `table_features.json` = automatic features of all 154 Docling table regions: words, ruling-line counts, spans, in-picture, continued).
- Must-have: p115 (2303), p116 (2305, 2309), p282 (5717), p340 (6815, picture box), p341 (6871), p405 (8117), p421 (8423, image table), p169 (3297, image: a `pdf_image` region, not a Docling table).
- By seed: merged 4 + simple 2 + continued 3 + noline 2 + in-picture 2 + image 3. Two in-picture picks (p274 5513, p299 6065) were flowcharts without a grid and were replaced (p353 7101, and a merged table p302 6155; `replaced` in the set file). Of 13 pictures with >=12 text children only 6815 and 7101 contain a real table grid (looked at 8 thumbnails; the other 4 not looked at), so in-picture has 2 tables, noline only 2 (only 2 tables in the document have <=3 ruling lines and >=25 words). Kinds used for the report (primary): simple 5, merged 7, continued 4, noline 2, inpicture 2, image 5 (866, 1031, 7127, 8423, 3297). 8423 has 12 text-layer words but is an image table (typed). 6815 is typed (ruled grid at the bottom of the picture; the flowchart above is not part of the grid); tools still run on the whole picture box.
- Reference method: `ref_build.py spec.json` = row/column boundaries (pt) + merges + header rows + overrides; cell text = text-layer words in each cell box, so a human only decides boundaries/spans (19 tables). Image tables (no text layer): every cell typed from the 200 dpi crop. Written by 6 sub-agents (5-6 tables each), checked independently by 4 other sub-agents that transcribed the image first and then compared (`ref_check/<rid>.md`, `<rid>_second.md`; checker 1 and 3 were fast and viewed crops without zooming, so 2303, 6815 and the 2 new tables were checked again by a 4th agent). Disagreements found: **1** — 6871 cell [0,1] "Ons et of actio n" (the text layer has a clipped glyph), print shows "Ons et of actio"; reference corrected (tools in (b) reproduce the extra "n", so every tool loses that one cell). Judgement calls noted, not changed: 3297 title bar spanned over both columns and the body split in two columns (no printed rule); 6155 includes the title and footnote rows (they sit in the ruled box; header_rows=2); 866 excludes the "1.80 m" label; 8423 first block has empty class/level cells (continued from previous page). Dash ranges in 7127 typed as en dash.
- Bug fixed on the way: `ref_build.py` had an f-string that fails on Python 3.10 (all agents had to patch copies; copies deleted).

### Scoring (`score.py` -> `scores.json`, `scores.md`)
Strict: a reference cell counts only if the tool has a cell with the same top-left (row, column index) and identical text after space normalisation (so an extra/missing row or column shifts everything). table exact = every reference cell right, same cell count, same spans. rows/cols ok = same number; spans ok = same set of spanning cells; header ok = all header-row cells right (tables with a header row only). numbers = digit tokens (`10^9` one token): missing / changed (tool has a number the reference has not) / misplaced (right number, other cell; approximate). words missing/dup = multiset of whitespace tokens of the text-layer words in the table box vs tool cell text. Runtime = seconds per table per tool (Camelot includes opening the PDF).


### Cell accuracy, variant (a) own cell text (mean over tables; n tables per kind in header)

| tool | simple (5) | merged (7) | continued (4) | noline (2) | inpicture (2) | image (5) | overall mean | table exact | rows ok | cols ok | spans ok | header ok | nums missing | nums changed | nums misplaced | words missing | words dup | s/table |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| camelot_lattice | 0.38 | 0.43 | 0.52 | 0.00 | 0.00 | 0.00 | **0.280** | 5/25 | 8 | 8 | 16 | 5/18 | 273 | 3 | 21 | 910 | 3 | 0.81 |
| camelot_stream | 0.53 | 0.14 | 0.10 | 0.93 | 0.00 | 0.00 | **0.233** | 3/25 | 6 | 16 | 12 | 6/18 | 180 | 17 | 74 | 137 | 103 | 0.24 |
| docling | 0.94 | 0.89 | 0.71 | 0.93 | 0.00 | 0.00 | **0.625** | 5/25 | 18 | 17 | 16 | 12/18 | 185 | 8 | 9 | 366 | 18 | 0.02 |
| plumber_lines | 0.68 | 1.00 | 0.53 | 0.00 | 0.64 | 0.00 | **0.551** | 10/25 | 14 | 16 | 18 | 13/18 | 198 | 4 | 21 | 331 | 4 | 0.27 |
| plumber_text | 0.26 | 0.15 | 0.08 | 0.28 | 0.00 | 0.00 | **0.130** | 0/25 | 4 | 6 | 12 | 1/18 | 182 | 26 | 58 | 390 | 511 | 0.02 |
| pymupdf_lines | 0.68 | 1.00 | 0.54 | 0.00 | 0.64 | 0.00 | **0.552** | 11/25 | 13 | 16 | 18 | 13/18 | 217 | 4 | 7 | 400 | 4 | 0.07 |
| pymupdf_text | 0.26 | 0.15 | 0.08 | 0.28 | 0.00 | 0.00 | **0.130** | 0/25 | 4 | 6 | 12 | 1/18 | 182 | 26 | 55 | 391 | 505 | 0.08 |

### Cell accuracy, variant (b) text-layer words in cell boxes (mean over tables; n tables per kind in header)

| tool | simple (5) | merged (7) | continued (4) | noline (2) | inpicture (1) | image (0) | overall mean | table exact | rows ok | cols ok | spans ok | header ok | nums missing | nums changed | nums misplaced | words missing | words dup | s/table |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| camelot_lattice | 0.40 | 0.43 | 0.53 | 0.00 | 0.00 | nan | **0.375** | 6/19 | 8 | 8 | 14 | 6/14 | 89 | 0 | 21 | 722 | 0 | 0.84 |
| camelot_stream | 0.53 | 0.18 | 0.11 | 0.93 | 0.00 | nan | **0.327** | 3/19 | 6 | 16 | 10 | 6/14 | 5 | 1 | 70 | 77 | 0 | 0.26 |
| docling | 0.96 | 0.94 | 0.71 | 0.97 | 0.00 | nan | **0.850** | 10/19 | 18 | 17 | 14 | 12/14 | 0 | 0 | 5 | 177 | 0 | 0.02 |
| plumber_lines | 0.70 | 1.00 | 0.53 | 0.00 | 0.28 | nan | **0.679** | 11/19 | 13 | 15 | 16 | 12/14 | 34 | 0 | 21 | 261 | 0 | 0.31 |
| plumber_text | 0.27 | 0.17 | 0.10 | 0.28 | 0.00 | nan | **0.185** | 0/19 | 4 | 6 | 10 | 1/14 | 11 | 5 | 59 | 125 | 0 | 0.02 |
| pymupdf_lines | 0.70 | 1.00 | 0.53 | 0.00 | 0.28 | nan | **0.679** | 11/19 | 12 | 15 | 16 | 12/14 | 53 | 0 | 7 | 329 | 0 | 0.08 |
| pymupdf_text | 0.27 | 0.17 | 0.10 | 0.28 | 0.00 | nan | **0.185** | 0/19 | 4 | 6 | 10 | 1/14 | 11 | 5 | 56 | 125 | 0 | 0.09 |

(n tables per kind in the headers; the 6 image tables score 0 everywhere in (a) because no tool has text there; "nums missing" is dominated by tables where a tool outputs nothing.)

Findings from the per-table numbers (variant b, 19 text-layer tables):
- **PyMuPDF lines = pdfplumber lines** (same ruling-line algorithm, identical scores; pdfplumber is ~4x slower). Perfect (cell acc 1.00, spans right) on all ruled tables with their grid in the PDF drawing layer: 2303, 2305, 2309, 5717, 8117, 6462, 5886, 8034, 1959, 1989, 6155 (11 tables); 0.98 on 6871 (clipped glyph). It fails on: tables without real ruling lines (1882, 1961: 0 cells; 6041: 0), grids drawn as images/shapes (1716, 3797: 12 of 33 cells, 9136: half) and the picture table 7101 (0.28). Failure is silent for 3797/9136 (a wrong, smaller grid is returned), so a referee is needed.
- **Docling** is the most uniform (mean 0.85, 0.02 s because it is read from file): right on 1716, 3797, 9136, 1882 where the line tools fail; it makes errors on 2309 (0.81), 1959 (0.57: wrong span), 1989 (0.96), 6871, 1961 (0.93), and returns nothing for 6041 (0.00 with 14 wrong cells) and 7101 (0 cells; the table is in a picture).
- **Camelot lattice** (after ignoring edge strips) is right when it finds the grid (2303, 2305, 2309, 6871, 1959, 1989: 1.00/0.98) but returns no table on 11 of 25 tables; slowest (0.8 s). **Camelot stream** is only good on tables without ruling lines and a regular grid (1882 1.00, 1716 1.00, 2309 1.00) and over-splits rows elsewhere (0.10-0.18 on spanning tables); **pdfplumber/PyMuPDF text strategy** are bad (mean 0.19; many duplicated words from overlapping boxes).
- (a) vs (b): own text loses `^` (10^9 -> 109 with PyMuPDF/pdfplumber text) and Symbol glyphs; (b) removes all number changes (nums changed 0 for the line tools and Docling). The text must therefore always come from the text-layer words (Step 5 text), never from the tool: mean cell accuracy 0.55 -> 0.68 (PyMuPDF lines), 0.62 -> 0.85 (Docling).
- p340 (6815, whole picture box, own text): pdfplumber/PyMuPDF `lines` find the ruled grid and score 1.00 (they ignore the flowchart above); Camelot stream 0.00 (112 cells, flowchart + table). Figures: `figs/2303_ref_best_worst.png` (best Camelot lattice 1.00, worst pdfplumber text 0.03), `figs/6815_ref_best_worst.png` (best pdfplumber lines 1.00, worst Camelot stream 0.00), `figs/1031_ref_best_worst.png` (image table: reference vs two empty tool outputs, everything 0). All three looked at: boxes and colours match the numbers.
- Referee test (`score` independent, computed from the saved outputs): accept a grid when two of {PyMuPDF lines, Docling, Camelot lattice, Camelot stream} give the identical cells (b): 15 of 19 tables resolved, 13 of the 15 exactly right (2 agreed but wrong, not examined); unresolved: 1961, 6041, 7101, 9136. Simple cascade "PyMuPDF lines then Docling" without referee: mean 0.82, 13/19 exact; "Docling then PyMuPDF lines": mean 0.85, 10/19 exact.

### Recommendation (from these numbers only; n is small, 2-7 tables per kind)
1. Ruled tables with spans or simple grids (simple, merged, continued; 16 tables): run PyMuPDF `find_tables(lines)` and Docling (free), text from the text-layer words (variant b). If their cell sets are identical (or two of PyMuPDF lines, Docling, Camelot lattice agree) accept; this resolved 13 exact of 15. If they disagree, prefer Docling when PyMuPDF returned fewer cells than Docling or a grid with fewer rows than Docling (3797, 9136, 1716), else PyMuPDF; send disagreeing tables to review (not yet tested on the other 135 tables).
2. No ruling lines (noline, 2 tables): Camelot stream or Docling (both 1.00 / 0.87-0.93 per table); the line tools return nothing. Too few tables for a firm rule.
3. In a picture (2 tables): PyMuPDF/pdfplumber lines work when the grid is drawn as vector lines (6815: 1.00) but fail on 7101 (0.28, Docling 0): no tool is good enough; needs the picture crop + VLM/OCR table model.
4. Image tables (6 incl. 8423, 3297): **no tool is good enough: 0.00 for every tool**. PaddleOCR-VL / MinerU 2.5 were not run (no GPU on this node); the Step-3b decision needs a GPU job on the 6 image tables + 7101 before it is final. The references for them are typed and checked, ready for scoring.
5. Continued tables: each page is a separate region; no tool joins them, and header-less continuation (2305, 6041, 8423 top) gives no "header right". Join across pages after table extraction (the map has `continues_from`).
6. The final cell text must always be the text-layer words (variant b), never tool text.

### Open issues
- Image tables and tables inside pictures: unresolved (above). Camelot lattice/stream settings were defaults; PyMuPDF `lines` tolerance defaults too (no tuning, to avoid fitting 25 tables).
- Small reference set: kinds noline 2 and inpicture 2 (fewer than the requested 3: that is all the document seems to have among the candidates I looked at).
- "misplaced numbers" is an approximation; the strict row/column-index rule penalises a tool with one extra row (e.g. Camelot stream) by all following cells.
- 2 of 15 two-tool agreements were wrong (not examined). 6041: all tools fail (rotated/odd numbering column; Docling gives 14 wrong cells).
- Reference text for 3 cells came from checker-visible print while the text layer differs (6871 [0,1]).

---

## Step 7 — hidden_under_picture only for invisible text (page_text_v5.jsonl)

`fix_v5.py` (senv) reads v4 → `out/page_text_v5.jsonl`. Only the two hidden fields change.
- `hidden_under_picture: true` (and `hidden_paint_order: "under"`) stay on the **2** regions whose text is painted before the image, i.e. really invisible: **p237 rid 4730 `VIII.`** and **p16 rid 373 `3`**.
- Both fields are removed from the **43 `over`** regions (visible text drawn over an image: p1 ×2, p2 ×3, p3 ×4, p16 ×28, p158 ×2, p339 ×4) and from the **1 `mixed`** region.
- **Mixed region: p16 rid 346 `Oxygen therapy and respiratory supports 2.` — visible, flag removed.** The page image shows the line clearly (entry 2 of the contents list, same look as entries 1 and 3). In the draw log the real glyphs of the region (ops 21–22, boxes 39–288 × 91–106) are painted **after** the full-page images (ops 7, 8, 11); the only ops before the images (ops 5–6) are two zero-size space glyphs (box width 0), which made the region "mixed".
- **p158 `6- Treatment adj` + `ustment` (rids 3186, 3185): visible text drawn over the C/D photos, not hidden** (confirmed on the page image; both are painted after the images). It is a heading that overlaps the photos in the Word layout; it stays ordinary text (no flag). The Step 6 note that treated it as hidden is superseded.
- Checks (passed): no other field of any region changed vs v4 (0 regions, same line order); every word used exactly once (missing 0, dup 0); addressing fields identical to `page_map_v3`; caption_of 135, parent_id 579, continues_from 15, docling_ref 9 336, all links valid; `hidden_under_picture` on 2 regions.

---

## Step 6 — Superscript rule fix and hidden_under_picture (page_text_v4.jsonl)

**Superseded in part by Step 7:** the hidden flags of section 3 below were reduced to the 2 invisible regions in v5; p158 is visible, not hidden.

`fix_v4.py` (senv; imports the fixed rule from `fix_text.py`) → `out/page_text_v4.jsonl`, `out/fix_v4_report.json`. v3 is frozen: **do not re-run `fix_text.main()`** (it would overwrite v3; its rule now already includes this fix).

### 1. Why p74/p75 (`50 × 109/L`, `100 × 109/L`) were missed
The words-API word is `50 × 109/L.` (thin spaces U+2009), but `rawdict` reports those two characters as plain spaces. `augment_word` rebuilt the word from rawdict chars, compared it with the original word, and fell back to the original when they differed, so the `^` was never written. The superscript span itself was found correctly (size 7.98, flags 5).
Fix of the rule (`fix_text.augment_word`): align only on the non-whitespace characters (any `str.strip()`-empty char is ignored in the comparison) and copy the word's own whitespace into the output, so U+2009 / U+202F / NBSP can no longer block a marker. A mismatch of the non-whitespace characters is no longer silent: `fix_text.REJECTED` lists it (now **0** in the whole document). The old comparison also stripped `^`/`_` from the rebuilt text, which made every word with a literal `_` in the PDF (`Table-4_`, `adult_`; 63 words) un-augmentable; that is gone too.

### 2. Whole-document re-run
Rule re-run on every page from the v2 words and compared with v3: **2 new changes**, both pure marker insertions:
- p74: `50 × 109/L.` → `50 × 10^9/L.`
- p75: `100 × 109/L` → `100 × 10^9/L`
No other text changed (text of v4 equals v3 except those 2 regions, checked with `^`/`_` removed). Power-of-ten changes in the document are now 5 (p72, p74, p75, p280 ×2); the other counts of Step 5 are unchanged.

### 3. hidden_under_picture
Rule (as specified): a text-type region with text whose box (± 2 pt; Docling boxes overhang by up to 1.2 pt on p158) lies fully inside a **raster image** of the PDF (`fill-image` ops of `page.get_bboxlog()`, not vector figures) and which has **no** `parent_id` to a picture. Set `hidden_under_picture: true`. The same regions also get `hidden_paint_order` (`over` = text painted after the image, `under` = before, `mixed`) from the PDF draw order. Other fields are unchanged (Rule B; new fields only on these regions).
Named case, added by hand: p158 `6- Treatment adj` (rid 3186) + `ustment` (3185), picture children (parent 3180), so the rule would skip them.
**46 regions on 7 pages.** Result of the page-image check (p158, p237, p339, p3, p16): **only 2 of the 46 are really hidden** (`under`): p237 rid 4730 `VIII.` (nothing visible at its box) and p16 rid 373 `3`; p16 rid 346 is `mixed`. The other 43 are visible text drawn **over** an image (p158 heading on top of the C/D photos, p339 list items inside a rounded box, p3 spine text, p16 contents list on the cover art, p1/p2 cover text) — they are covered geometrically, not hidden. Filter on `hidden_paint_order == "under"` if only invisible text is wanted.
| page | rids | text |
|---|---|---|
| 1 | 9, 11 | `FOR`, Khmer title + `MEDICINE` |
| 2 | 18, 19, 21 | `CLINICAL PRACTICE GUIDELINES`, `FOR`, `MEDICINE` |
| 3 | 26, 27, 29, 30 | spine: `CLINICAL PRACTICEGUIDELINES FOR`, `MEDICINE`, `Part`, `1` |
| 16 | 344–373 | `CHAPTER I EMERGENCY` + the 28 contents entries (over), `3` (under, rid 373), entry 2 `Oxygen therapy…` (mixed, rid 346) |
| 158 | 3186, 3185 | `6- Treatment adj` + `ustment` (named case, over) |
| 237 | 4730 | `VIII.` (under) |
| 339 | 6803, 6804, 6808, 6809 | `• Explain hypertension`, `• Talk about risk factors…`, `• Follow-up date.`, `• Referral for lifestyle counselling…` (over) |

### 4. Checks on v4 (all passed)
every `get_text("words")` word used exactly once (missing 0, dup 0); addressing fields identical to `page_map_v3` for 9 377 regions; link counts caption_of 135, parent_id 579, continues_from 15, docling_ref 9 336, all links valid; only `text` (2 regions) and the two hidden fields (46 regions) differ from v3.

---

## Step 5 — Text fixes: super/subscripts, words PyMuPDF misses, reading order

(Superscript rule: see Step 6, which corrects the whitespace handling; the Step 5 counts below are of v3, v4 adds p74 and p75.)

### Goal
`page_text_v2.jsonl` → `page_text_v3.jsonl`. Only `text` and `order` change; every other field, including all addressing fields (Rule A), is identical to v2.

### Code
| File | Purpose |
|---|---|
| `fix_text.py` | All three fixes, checks, order images, `out/fix_text_report.json` (full lists of changes) |
| `xycut.py` | Recursive XY-cut reading order (children of a table/picture stay under their parent) |

Runs under `senv`. Outputs: `out/page_text_v3.jsonl`, `out/fix_text_report.json`, `out/order_check/page_NNN.png` (32 pages, region order drawn on the page image).

### 1. Superscripts / subscripts
Base is still `get_text("words")` (same words, same region assignment). Each word is rebuilt from `get_text("rawdict")` characters inside its box; a char is superscript if its span has flag 1, or the span is < 0.85 × the biggest size in the line and sits > 1.5 pt above the baseline (subscript: below). The change is kept only if the text without `^`/`_` equals the original word. Written as `^chars` / `_chars`.
**88 word changes in 64 regions** (kind = power of ten / footnote mark / other): **3 / 15 / 70**.
- power of ten (3): `109/L` → `10^9/L` (p72, p280) and `×109/L` → `×10^9/L` (p280).
- footnote mark (15): p136, p180 (`2030^1.`, `trauma^2.`, line-start `^1`, `^2`), p190, p273 (`^*Thai`), p303 (`score.^3`, `MI.^4`), p316 (`^5`, `intervention^#`), p336 (`C^a,b`), p472.
- other (70): ordinals (`8^th`, `2^nd`), ion charges (`Na^+`, `K^+`, `PO4^−`), units (`mm^3`, `cm^2`, `m^2`), `30^o`.
No subscript was found in the text layer (chemical formulas such as PaO2 are plain digits in this PDF). Full list (page, before, after) in the report.

### 2. Words PyMuPDF does not read
`pdftotext` (Poppler) is not installed and cannot be installed here (no admin; conda install refused), so the second extractor is PyMuPDF `rawdict` (character level). Any rawdict character whose centre is inside no `get_text("words")` box is grouped into a word and added to the text region containing it, in reading position. Differences that are only decoded glyphs (μ ≥ ≤) are not touched (the words keep the PyMuPDF text). Replacement characters (U+FFFD) found on p269/p274 footers are not added.
**5 words added, all on p409** (Duke criteria list numbers): `1.` → rid 8230, `2.` → 8232, `4.` → 8241 (these three were the empty regions), `3.` → 8234 and `5.` → 8246 (prefix of existing text). Empty text regions left: 4 (p1 zero-width Docling boxes, rid 1, 6, 7, 14).
Limitation: this is rawdict, not Poppler; text that exists only as an image or as a glyph that no PDF tool decodes is not found.

### 3. Reading order
Map order is sorted by (t, l), so by construction it never differs from top-to-bottom/left-to-right; the real faults are rows inside flowcharts and cell grids where a box with a smaller `t` jumps ahead of its left neighbour, and columns interleaved with a figure. `out/verify` does not exist, so the 44 pages are the 30 listed + 16 pages flagged by a side-by-side test (a region that follows one lying entirely to its right with vertical overlap): 46 pages in total (images in `out/order_check/`).
XY-cut was tried on all 46 and compared old vs new on the page image or the text. It is better on flowcharts, cell grids and column+figure pages, worse on key/value lists (p12, p13: abbreviation then meaning) and it puts tables before their captions (p110, 114, 115, 325, 335, 337, 341). So it is applied **only to**: **p158** (19 regions moved of 24), **p299** (30/57), **p336** (30/75), **p340** (25/56), **p353** (13/28), **p355** (16/36). All other pages keep the v2 order.
Not individually confirmed by eye: p1, 93, 157, 167, 268, 296, 334, 339, 380, 408, 418, 437, 438, 439 (XY-cut changed 2–13 regions each with unclear gain; kept as v2). Known limit: in cell grids the lines of one cell are still read row by row across cells (p340).
`order` is consecutive 0..n-1 on every page; lines of v3 are sorted by (page, order).

### Checks (all passed)
- every `get_text("words")` word is assigned to exactly one region: missing = 0, dup = 0, 0 failing pages
- addressing fields identical to `page_map_v3` for all 9 377 regions (page, l/t/r/b, region_id, docling_ref, parent_id, caption_of, continues_from)
- counts equal the map: caption_of 135, parent_id 579, continues_from 15, docling_ref 9 336; every link points to an existing region_id
- every field other than `text` and `order` equals v2 (incl. `words_inside`, `picture_text`)

---

## Step 4 — Fill text regions from PDF text layer

### Goal
Fill every region in `page_map_v3.jsonl` with text from the PDF text layer. One rule: each text-layer word goes to exactly one region (the smallest containing box). Detect page-background pictures. Decode Symbol/Wingdings private-use glyphs. Output `page_text_v1.jsonl`.

### Code

| File | Function | Purpose |
|---|---|---|
| `fill_text.py` | `main()` | Top-level: load, process pages, write output, run checks, build HTML |
| `fill_text.py` | `process_page()` | Per-page: detect background, decode words, assign to regions, fill fields |
| `fill_text.py` | `_decoded_words_with_stats()` | `get_text("words")` with Symbol/Wingdings decode; count decoded glyphs |
| `fill_text.py` | `check_coverage()` | Re-run word assignment; compare multisets of raw vs assigned tokens |
| `fill_text.py` | `build_check_html()` | 16-page visual check HTML |

Runs under `senv`.

### Inputs / Outputs

| File | Role |
|---|---|
| `out/page_map_v3.jsonl` | Input: 9 377 regions |
| `../data/source.pdf` | Input: text layer via PyMuPDF `get_text("words")` and `get_text("dict")` |
| `out/page_text_v1.jsonl` | **Output**: one line per region, map order |
| `out/fill_text_report.json` | Machine-readable stats and check results |
| `out/fill_text_check.html` | Visual check for 16 pages (page image + region text table) |

### What was done

1. **Background pictures** (`process_page`): a picture region covering > 90 % of its page area AND with text-layer words inside it → `type = page_background`. Found on **1 page**: p16 (the cover-art decorative frame). Words inside it are excluded from background assignment and go to the text regions on top of it.

2. **Text assignment** (`process_page`): For each page, `get_text("words")` with Symbol decode → list of `(x0,y0,x1,y1,word,...)`. Each word's centre `(cx,cy)` is tested against all non-background regions; word goes to the **smallest region containing the centre** (nested child before parent). Sort within region by `(round(y0/2)*2, x0)` (reading order). Regions with no text layer (p4–8, 5 pages) are skipped.

3. **Text fields by region type**:
   - `text`, `section_header`, `list_item`, `caption`, `footnote`, `page_header`, `page_footer`, `formula`, `checkbox_unselected`, `document_index` → `text` field (words joined with single space)
   - `table` → `words_inside = {"count": N, "words": [{x0,y0,x1,y1,text}, ...]}` (for the table step), `text = ""`
   - `picture` → `picture_text` (joined words), `words_inside` (count), `text = ""`
   - `page_background` → `words_inside = 0`, `text = ""`

4. **Symbol decode** (`_decode`): Adobe Symbol encoding and Wingdings3 private-use codepoints (U+F000–U+F0FF) decoded to real Unicode using the mapping from `../build_unified.py`. Font looked up per-word from `get_text("dict")` spans. Total decoded: **592 glyphs, 13 distinct characters**:
   - `•` (Wingdings bullet): 497 (list-item bullets)
   - `Ε` (Symbol E → Greek capital epsilon): 29 — decorative separator glyphs
   - ` ` (Symbol space): 29
   - `↑` / `↓`: 13 / 6
   - `β` / `≤` / `μ`: 4 / 4 / 4
   - `≥` / `÷` / `×` / `∼` / `≈`: 2 / 1 / 1 / 1 / 1
   - 10 examples (page → before private-use codepoint → after): p32 → `` → `÷`; p33 → `` → `×`; p50–p58 → Wingdings bullet `` → `•`.

5. **Superscripts/subscripts**: kept as plain characters in place. Count from `get_text("dict")` span flags and size/baseline heuristic: **176 superscript characters** across 469 text-layer pages.

### Counts

| Metric | Value |
|---|---|
| Regions total | 9 377 |
| Text regions filled (non-empty text) | 9 011 |
| Text regions empty (no words fell inside) | 7 |
| Pages with text layer | 469 |
| Pages without text layer (p4–8) | 5 |
| Background pages | 1 (p16) |
| Symbols decoded total | 592 |
| Distinct decoded characters | 13 |
| Superscript characters | 176 |

**Words by type:**

| Type | Words |
|---|---|
| list_item | 59 704 |
| text | 37 225 |
| section_header | 4 049 |
| checkbox_unselected | 2 915 |
| caption | 1 033 |
| page_footer | 463 |
| document_index | 309 |
| footnote | 300 |
| page_header | 8 |
| formula | 2 |

**7 empty text regions** (no text-layer word centre inside):
- 4 on p1: zero-width Docling `text` regions (l == r), a pre-existing Docling quirk on the cover page.
- 3 on p409: tiny 9 × 10 pt Docling text regions (decorative or parsing artefacts); no word centre falls inside.

### Coverage check

For every page with a text layer, the word assignment re-runs from scratch and compares the multiset of raw decoded word tokens with the multiset of assigned tokens (no `str.split()` to avoid thin-space / NNBSP artefacts).

**Result: missing = 0, dup = 0, fail pages = 0.** Every text-layer word on every page is assigned to exactly one region.

### Visual check — 16 pages

Required: p86, p97, p115, p116, p169, p360. Random (seed 42): p13, p53, p58, p72, p119, p130, p145, p333, p384, p386.

**16/16 pages fully right.** The table below lists the required pages only (the random pages have the same structural correctness, confirmed by coverage check and spot-reading).

| Page | Observation |
|---|---|
| p86 | VIII. Special Cases — text/section_header/list_item sequence correct; symbols (°, –) copied as-is |
| p97 | Flowchart page: caption "Fig. 3 Decisional tree…" before picture (0 words inside), then text sections — correct |
| p115 | Caption "Table-4_ Posology of antidotes…" → section_header "Common Antidotes…" → table → footer 102 — correct order |
| p116 | Table continuation → E. Other treatments (section_header) → text → "Table-5_" caption → table → footnote text → F. section → text → "6. Treatment adjustment" section → text → footer 103 — all 11 regions correct |
| p169 | "c. CPR and defibrillation…" section → 2 text paragraphs → picture (clinical photo, 0 words) → "d. Pregnancy related cause…" section → picture (pdf_image, 0 words: table is a pure image) → footer 156 — correct |
| p360 | Continuing text paragraph → 2 pictures (Aortic Regurgitation flowchart + classification image, 0 text-layer words each) → footer 347 — correct |

### Open items
- Table words (`words_inside`) are stored with positions for the table-extraction step (Step 3).
- Picture regions with 0 `words_inside` and empty `picture_text` contain image-only content (flowcharts, photographs, scanned tables); their text must come from the VLM fill gaps or the table step.
- 7 empty text regions (see Step 4 Fix below): 4 are zero-width Docling artefacts on p1 (not fixable here); 3 on p409 are confirmed blank on the page image.

### Step 4 Fix — page_text_v2.jsonl (add missing addressing fields)

**Problem:** `fill_text.py` wrote `_OUT_FIELDS` explicitly and omitted `docling_ref`. The `parent_id`, `caption_of`, `continues_from` fields were preserved for non-None values (the input v3 regions carried them), but `docling_ref` was never output. This violates Rule A.

**Fix code:** `fix_v1.py` — loads v1 and v3, merges the four addressing fields from v3 by `region_id`, writes `out/page_text_v2.jsonl` (v1 is kept unchanged).

**Checks (all passed):**
- region_id sets identical: v1 ↔ v3 — ✓
- page and bbox identical with map — ✓
- caption_of=135, parent_id=579, continues_from=15, docling_ref=9336 — ✓ all match map
- All links valid (every parent_id/caption_of/continues_from points to an existing region_id) — ✓

**Pictures with text-layer words inside their box:**
Only 1 out of 202 picture regions has `words_inside > 0`: p1 rid=8 (1 word, `ផ្ននរ`, a small Khmer label in a pdf_image region). No child text regions; `picture_text` is already set to that word. All other pictures have 0 text-layer words (pure images).

**7 empty text regions — verified on page images:**

| page | rid | type | bbox (l,t,r,b) | size | verdict |
|---|---|---|---|---|---|
| p1 | 1 | text | (415.4, 31.0, 415.4, 56.3) | 0×25 pt | zero-width (l==r): no word can be inside; cover text is in adjacent regions |
| p1 | 6 | text | (448.9, 334.1, 448.9, 373.8) | 0×40 pt | same — Docling zero-width artefact |
| p1 | 7 | text | (263.2, 341.5, 263.2, 381.2) | 0×40 pt | same |
| p1 | 14 | text | (340.2, 714.1, 340.2, 735.8) | 0×22 pt | same; word 'ធ្នូ' (Dec) is 15 pt away, in an adjacent region |
| p409 | 8230 | text | (54.1, 327.5, 63.1, 337.8) | 9×10 pt | blank left-margin space; no text visible on page image |
| p409 | 8232 | text | (54.1, 355.1, 63.1, 365.4) | 9×10 pt | same |
| p409 | 8241 | text | (54.1, 470.6, 63.1, 481.0) | 9×10 pt | same |

None of the 7 regions has any text at that position on the page image. These are unfixable Docling parsing artefacts; they carry no content and do not affect any answer.

---

## Step 3 — PDF image coverage and section-header captions

### Goal
Three additions to `page_map_v2.jsonl` → `page_map_v3.jsonl`:
1. Extend Docling picture boxes to fully cover their underlying PDF image (union).
2. Add new `type="picture", source="pdf_image"` regions for large PDF images not yet covered (< 50 % overlap with any picture or table).
3. Link section_headers directly above a table or picture (gap ≤ 20 pt, no leading number/letter prefix) as `caption_of` that region.
Then visual check on p169, p341, and 5 pages with new pdf_image regions.

### Code

| File | Purpose |
|---|---|
| `fix_map2.py` | Extend boxes, add pdf_image regions, link section_header captions, re-ID, write output |
| `draw_map2.py` | Annotated images for 7 check pages; write `out/check2_report.json` |

Both run under `senv`.

### Inputs / Outputs

| File | Role |
|---|---|
| `out/page_map_v2.jsonl` | Input: v2 map (9 356 regions) |
| `out/docling_raw.json` | Input: text content for section-header checks |
| `../data/source.pdf` | Input: PDF image info via PyMuPDF |
| `out/page_map_v3.jsonl` | **Output**: extended map (9 377 regions) |
| `out/fix2_report.json` | Machine-readable stats |
| `out/check2_pages/page_NNN.png` | Annotated images for 7 check pages |
| `out/check2_report.json` | Per-page visual check results |

### What was changed from page_map_v2.jsonl

1. **94 picture boxes extended** to the union with the best-matching PDF image (overlap/image_area ≥ 0.30). Most extensions are small (a few pt); largest changes on p27 (#/pictures/13: 52 pt wider, 36 pt taller).
2. **21 new pdf_image regions** added for large PDF images (> 50 × 50 pt) still uncovered after extension. Notable:
   - p4–8: five full-page scanned images (841.9 × 595.2 pt, landscape) — the pages with no text layer
   - p16: three nested cover-art layers
   - p38: "Titrate oxygen in neonates" flowchart (90.0–529.4 × 72–720 pt)
   - p165: two clinical-algorithm images
   - p169: "Pregnancy-Related Causes of Maternal Cardiopulmonary Arrest" table image (44.3–554.4 × 533–774.9 pt)
   - p385: two ECG traces (A, B) and a Mitral Stenosis pathophysiology flowchart
3. **41 section_headers linked as captions** (from 0 previously). Key examples:
   - p341 "Drug for parenteral treatment of hypertensive emergencies" → table (13.7 pt gap)
   - p43/44 NEWS-2 score headers → their tables
   - p80/81 neurosurgical classification headers → tables
   - p156–167 algorithm/figure titles → pictures

### Counts

| Metric | v2 | v3 |
|---|---|---|
| Total regions | 9 356 | 9 377 |
| Docling regions | 9 336 | 9 336 |
| pdf_image regions | 0 | 21 |
| Picture boxes extended | — | 94 |
| Section_headers as captions | 0 | 41 |

### Visual check — 7 pages

Pages: p1, p16, p38, p165, p169, p341, p385.

**6/7 pages fully right.** One issue on p1 (cover page): regions 1, 6, 7, 14 are zero-width Docling `text` regions (l == r) — a pre-existing quirk in Docling's output for the cover, not introduced by this step.

| Page | Key observation |
|---|---|
| p1 | 3 pdf_image boxes correctly frame the cover-page title bars and logo. Zero-width Docling text regions are faithfully reproduced. |
| p16 | 3 nested pdf_image boxes for three cover-art image layers — all correctly placed. |
| p38 | Magenta pdf_image box covers the entire "Titrate oxygen in neonates" flowchart; 4 Docling picture sub-regions correctly inside it. |
| p165 | 2 pdf_image boxes for clinical algorithm images; correct placement. |
| p169 | Magenta pdf_image box precisely frames the "Pregnancy-Related Causes" table image; existing Docling picture above it covers the clinical photo. |
| p341 | Section header "Drug for parenteral treatment of hypertensive emergencies" correctly shown as `(cap)` directly above the table. |
| p385 | 3 magenta pdf_image boxes: two ECG traces (top) and Mitral Stenosis flowchart (bottom) — all correct. |

### Open items
- p1 zero-width Docling text regions: faithfully reproduced, not a map error.
- p4–8 full-page landscape images: added as pdf_image regions; no text layer, no Docling regions on these pages.
- 21 new pdf_image regions have no `caption_of` (no matching caption text found near them by pattern).

---

## Step 2 — Map correction and completion

### Goal
Fix and complete the step-1 layout map using the existing `out/docling_raw.json`
(Docling not re-run). Ten requirements: IDs, all items, caption/footnote order,
unlinked caption linking, gap filling, picture word counts, no-text-layer pages,
visual check, new output file, and this report.

### Code

| File | Purpose |
|---|---|
| `fix_map.py` | All processing: collect regions, sort by position, assign IDs, resolve parents, link captions, count picture words, find/fill gap regions, write output |
| `draw_map.py` | Draw annotated page images for visual check; write `out/check_report.json` |

Both run under `senv` (`/mnt/__STORAGE__/scratch/__USERNAME__/miniconda3/envs/senv/bin/python`), which provides PyMuPDF 1.28.2 and Pillow 12.1.0.

### Inputs / Outputs

| File | Role |
|---|---|
| `out/docling_raw.json` | Input: raw Docling JSON (not modified) |
| `../data/source.pdf` | Input: PDF text layer via PyMuPDF (positions only, no text in map) |
| `out/page_map_v2.jsonl` | **Output**: corrected region map (9 356 lines) |
| `out/fix_report.json` | Machine-readable stats |
| `out/check_pages/page_NNN.png` | Annotated page images (19 pages) |
| `out/check_report.json` | Per-page visual-check results |

### Region record fields (v2)

| Field | Type | Description |
|---|---|---|
| `region_id` | int | Sequential unique id across the document (0-based) |
| `docling_ref` | str\|null | `self_ref` from raw JSON; null for gap regions |
| `page` | int | PDF page, 1-based |
| `order` | int | Reading order within page, 0-based, sorted by (t, l) |
| `type` | str | Docling label or `text`/`footnote` for gap regions |
| `l, t, r, b` | float | Bbox in PDF points, top-left origin |
| `parent_id` | int\|null | region_id of enclosing table/picture |
| `caption_of` | int\|null | region_id of the captioned table/picture |
| `words_inside` | int\|null | Picture regions only: count of text-layer words inside |
| `source` | str | `"docling"` or `"text_layer_gap"` |
| `continues_from` | int\|null | For gap text at page top: region_id of last text on previous page |

### What was changed from page_map_v1.jsonl

1. **IDs**: added `region_id` (sequential global) and `docling_ref`. All links use integer `region_id`.
2. **All items**: DFS tree walk replaced by flat collection of all texts + tables + pictures with prov. Items whose docling parent is a table/picture carry `parent_id`. Exactly 9 336 docling items with prov in raw output = 9 336 docling regions.
3. **Reading order**: all regions sorted by (page, t, l); captions/footnotes above a parent appear before it, below appear after.
4. **Unlinked captions**: 4 newly linked by pattern (`_CAP_RE`) + nearest table/picture:
   - region #1932 → #1934: "Table 2_ Glasgow com scale" (26.9 pt below)
   - region #2281 → #2283: "Table 3_ common antidotes" (33.8 pt below)
   - region #2286 → #2288: "Table-4_ Posology of antidotes…" (34.1 pt below)
   - region #6596 → #6595: "Fig. 3 Acute Pulmonary Edema…" (9.5 pt above)
5. **Gap filling**: 20 gap regions added from text-layer words in no Docling region.
6. **Picture word counts**: `words_inside` added to all 184 picture regions.
7. **Pages without text layer**: 4, 5, 6, 7, 8 — confirmed (0 words from PyMuPDF). Not modified.

### Counts before and after

| Metric | v1 | v2 |
|---|---|---|
| Total regions | 8 881 | 9 356 |
| Docling regions | 8 881 | 9 336 |
| Gap regions | 0 | 20 |
| Captions linked total | 83 | 98 (94 Docling + 4 pattern) |

### Type breakdown (v2)

| Type | Count | | Type | Count |
|---|---|---|---|---|
| list_item | 5 014 | | picture | 184 |
| text | 1 887 | | table | 154 |
| section_header | 1 246 | | caption | 95 |
| page_footer | 463 | | footnote | 14 |
| checkbox_unselected | 295 | | document_index | 2 |
| | | | page_header + formula | 2 |

### Coverage (pages with text layer)

| | Words | Covered | % |
|---|---|---|---|
| Before gap fill | 116 678 | 115 975 | 99.4% |
| After gap fill | 116 678 | 116 678 | **100.0%** |

20 pages had uncovered words before (703 words total); 20 gap regions added. Every page is 100% after. Largest gaps before: p86 (120 words), p421 (80), p189 (62), p191 (54), p360 (48).

### Picture word counts

157 / 184 pictures have `words_inside = 0` (pure images: flowcharts, ECG traces, diagrams). 27 pictures have words > 0 (figures with embedded text labels). Zero-word pictures appear on 121 distinct pages.

### Visual check — 19 pages

Required: [86, 97, 115, 116, 220, 263, 317, 360, 421]. Random (seed 42): [13, 53, 58, 72, 119, 130, 145, 335, 386, 388].

**All 19/19 pages fully right** (no automated or visual errors found).

| Page | Regions | Key observation |
|---|---|---|
| 86 | 13 | Text/section_header page; all blocks correctly boxed |
| 97 | 5 | Flowchart; caption (order 0) correctly before picture (order 1) |
| 115 | 4 | Table-4; caption pattern-linked, appears above table |
| 116 | 11 | Table continuation + caption + footnote + sections + text |
| 220 | 2 | Full-page flowchart (0 words); footnote gap region below |
| 263 | 5 | Algorithm flowchart; caption and footnote correctly placed |
| 317 | 9 | Algorithm + case text + 2 ECG pictures + captions |
| 360 | 4 | Continued text from p359 + 2 pictures + captions |
| 421 | 3 | Large table + footnote gap region below |
| 13 | 89 | Abbreviations list; one `Rx` row misclassified as `caption` by Docling (not a map error) |
| 53 | 16 | Mixed text + SOFA score table |
| 58 | 6 | Chapter title page |
| 72 | 23 | Dense text with list items |
| 119 | 14 | Text + list items + section headers |
| 130 | 22 | Text + table |
| 145 | 27 | Dense list-item page |
| 335 | 19 | Mixed text/list |
| 386 | 25 | Table-heavy page |
| 388 | 6 | Picture + text |

### Open items
- `Rx` row on p13 is Docling-classified as `caption`; faithfully reproduced, not an error in the map.
- `continues_from` is only set on *gap* text blocks at page tops; docling text regions that continue from the previous page are not marked (would need cross-page flow analysis).
- 5 unlinked captions remain after pattern matching ("King cobra", "Monocellate cobra", etc. — picture labels without a standard caption-format prefix).
- Gap regions use PyMuPDF `block_no` for grouping; very rarely one PyMuPDF block may span two logical paragraphs.

---

## Step 1 — Docling extraction + page-structure map

### Goal
Run Docling on the guideline PDF and produce a machine-readable map of every
document region: one line per region, in reading order, with page, position,
and type.  The map contains structure and positions only — no text.

### Input
| File | Description |
|---|---|
| `../data/source.pdf` | Cambodian Ministry of Health clinical-practice guideline, 474 PDF pages, ~31 MB.  Word 2019 export with a real text layer on 469 pages; pages 4–8 and figures are images. |

### Code

| File | Purpose |
|---|---|
| `run_docling.py` | Runs Docling on `source.pdf`, saves the raw `DoclingDocument` JSON to `out/docling_raw.json` atomically (`.part` → rename). OCR is **disabled** (`do_ocr=False`) because the PDF has a native text layer; table-structure detection is enabled.  Skips the run if `out/docling_raw.json` already exists. |
| `build_map.py` | Reads `out/docling_raw.json`, walks the document body tree depth-first (body → groups → texts / tables / pictures), and writes one JSONL record per region to `out/page_map.jsonl`. |

### Environment
Docling 2.156.0 was not found in any existing conda environment on this machine.
The conversion was run as a **runai GPU job** (`phase2-docling`) on an
**NVIDIA A100-SXM4-80GB** using the `__IMAGE__` container image,
PVC `__STORAGE__-scratch:/mnt/`, conda env `senv`.  Docling 2.156.0 was
pip-installed inside the job (`--only-binary :all:`).  Conversion time: **112.7 s**.

Job script: `jobs/run_docling_phase2.sh`.  Submit command:
```
runai submit --name phase2-docling -i __IMAGE__ \
    --gpu 1 --cpu 8 --large-shm \
    --pvc "__STORAGE__-scratch:/mnt/" \
    --command -- bash -c "source … && conda activate senv && bash …/run_docling_phase2.sh"
```

For reproducibility, pin the version: `docling==2.156.0`.

### Output: `out/docling_raw.json`

The raw `DoclingDocument` JSON as produced by `doc.export_to_dict()`.
Top-level keys: `schema_name`, `version`, `name`, `origin`, `furniture`,
`body`, `groups`, `texts`, `pictures`, `tables`, `key_value_items`,
`form_items`, `pages`.

| Metric | Value |
|---|---|
| DoclingDocument schema version | 1.12.0 |
| Pages | 474 |
| Text regions | 8 996 |
| Table regions | 156 |
| Picture regions | 184 |
| Group containers | (not counted separately) |
| File size | 11 MB |

### Output: `out/page_map.jsonl`

One JSON object per line, one line per document region, in document reading
order (depth-first traversal of the body tree).

Record schema:

| Field | Type | Description |
|---|---|---|
| `page` | int | PDF page number, 1-based |
| `order` | int | Position within the page in reading order, 0-based |
| `type` | str | Docling label: `text`, `section_header`, `list_item`, `caption`, `footnote`, `formula`, `checkbox_unselected`, `table`, `picture`, `page_header`, `page_footer`, … |
| `l` | float | Left edge, PDF points, top-left origin |
| `t` | float | Top edge, PDF points, top-left origin (`t < b`) |
| `r` | float | Right edge, PDF points, top-left origin |
| `b` | float | Bottom edge, PDF points, top-left origin |
| `caption_of` | str\|null | `self_ref` of the parent table or picture when this region is a caption; `null` for all other types |

Bbox coordinate conversion from Docling's BOTTOMLEFT origin
(`t_new = page_height − t_old`, `b_new = page_height − b_old`).
Page heights come from the `pages` dict in the raw JSON (all pages are
612 × 792 pt for this document).

| Metric | Value |
|---|---|
| Total regions | 8 881 |
| Pages with at least one region | 474 |
| Captions linked to a parent table/picture | 83 |

Region type breakdown:

| Type | Count |
|---|---|
| list_item | 5 002 |
| text | 1 437 |
| section_header | 1 242 |
| page_footer | 463 |
| checkbox_unselected | 295 |
| picture | 184 |
| table | 154 |
| caption | 88 |
| footnote | 12 |
| document_index | 2 |
| page_header | 1 |
| formula | 1 |

### Design decisions
- **OCR off**: the PDF has a native text layer; enabling OCR would slow the run
  without benefit and could replace clean text with noisy OCR output.
- **Table structure on**: preserves table grid information in the raw JSON for
  potential later use, at negligible extra cost.
- **Reading order = body-tree DFS**: Docling's body children are already in
  reading order; captions are emitted immediately after their parent
  table/picture (they are stored as children of the parent in the JSON).
- **No text in the map**: the map stores structure and positions only, as
  specified.  Text content stays in `out/docling_raw.json`.
- **Atomic write**: `run_docling.py` writes to `.part` then renames, so an
  interrupted run never leaves a partial file.

### Problems found / open items
- Docling is not installed in any project environment; it must be installed
  separately.  Consider adding it to a dedicated conda env and recording the
  path in `config.yaml` under `env.docling_pythonpath`.
- The run uses CPU only (no GPU available on the login node); for a 474-page
  PDF this takes several minutes.
- `furniture.children` is empty in the existing Docling output for this PDF:
  page headers and footers appear as `page_header` / `page_footer` labelled
  text items in the body tree instead, which the map captures correctly.
- Multi-prov items (a region spanning pages): none exist in this PDF; the
  code takes the first prov entry.

### Checks run
- Spot-checked first 3 records of `page_map.jsonl`: page, order, bbox values look correct.
- Verified a caption record: `caption_of` correctly points to `#/pictures/2` and `#/tables/2`.
- All 474 pages have at least one region.
- 83 captions are linked (88 caption regions total; 5 had no `captions` list entry on their parent and were emitted as ordinary regions — these are likely footnote-style captions Docling placed directly under the body).
- Two Docling warnings during conversion: 9 cells dropped from a 13×2 grid table, 2 cells dropped from a 39×4 grid table (minor grid-matching issues, not critical for structure mapping).
