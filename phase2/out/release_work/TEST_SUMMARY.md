# Test v7 (tests 1-14 on map v7 / tables v8 / figures_v3 / excluded_v3, C1-C13 on chunks_v5_256.jsonl)

Independent tester (a sub-agent that built and changed nothing; seed 20261208). The tester could not write this file (its Write tool refused report files), so **this SUMMARY is the tester's report transcribed by the builder without changes of content** (plus the section "Re-test after the chunk fixes", also a separate tester). Scripts, logs, drawings, `repro11/`, `repro12/` are in this folder. sha256 of the 8 data files re-checked by the tester after the run: unchanged.

## Pass / fail (first run, chunks as tested = `chunks_v5_as_tested.jsonl`)

| # | test | checked | failed | result |
|---|---|---|---|---|
| 1 | schema, links, Rule B | 9,396 regions, 173 tables, 9,377 page_text, 205 figures | 0 | PASS |
| 2 | completeness | 469 pages, 116,684 words, 7,626 numbers; pdfium, Poppler, PyMuPDF | 0 | PASS |
| 3 | numbers, units, signs | 2,105 pairs; 4 underlined ">" stored as >= | 0 | PASS |
| 4 | characters | 403,330 strings | 0 in v7 files | PASS (only the old `excluded.csv` p301 6150 is not NFC) |
| 5 | positions | all words, 200 sampled cells, 50 figure crops, 18 image tables drawn | see below | **FAIL** (inherited + new cell boxes) |
| 6 | order and continuity | 11,309 containers, 28 links | 63, all in excluded regions | PASS for indexed content, FAIL for excluded (unchanged) |
| 7 | tables | 173 tables, 18 image tables viewed | 0 new | PASS (sampled) |
| 8 | figures | 166 figures, 20 random re-cropped, 12 cut_by_box | 0 hard | PASS with remarks |
| 9 | references and links | 24 mentions | 0 | PASS |
| 10 | sections | 51 sections | 0 | PASS (automatic only) |
| 11 | excluded | 988 excluded | 0 | PASS |
| 12 | errata | 36 rows | 0 | PASS (limited) |
| 13 | reproducibility | apply11 and apply12 into empty folders | 0 | PASS (byte-identical, incl. 166 PNG + WebP) |
| 14 | visual | 11 of the 14 named pages viewed | 0 | PARTIAL |
| C1 | regions in chunks | 8,408 regions, 1,208 chunks | 0 | PASS |
| C2 | words and cells | 96,366 words, 3,505 cells | 7 list-marker glyphs | PASS with exceptions (3444, 5885, 6451, 6453, 6461, 6025, 6029: bullet glyphs removed from captions) |
| C3 | token limits | 1,208 | 0 | PASS (max 384) |
| C4 | section, one table, one figure | 1,208 | 0 | PASS |
| C5 | fields | 1,208 | 0 | PASS (s00_abbreviation_0003 printed_pages ['viii','ix']) |
| C6 | split tables | 36 tables, 121 part chunks | 1 | FAIL (minor): s46_infectious_endocarditis_0043 footnote-only part |
| C7 | image-only tables | 5 | 0 | PASS |
| C8 | figure text | 171 | 0 hard | PASS with remarks |
| C9 | 10 random per type | 30 chunks, 24 compared with the page image | 0 box errors | PASS for boxes; one content finding (= C12) |
| C10 | id_map_v5 | 1,210 rows | 0 | PASS |
| C11 | reference lists | 418 reference regions | 0 | PASS (21 pattern hits are source credits) |
| C12 | row groups, empty chunks | 36 tables, 85 boundaries | 3 stranded labels | **FAIL** (fixed afterwards, see re-test) |
| C13 | captions, repeated titles | 245 table + 171 figure chunks | 2 | **FAIL** (minor; fixed afterwards) |

### Details
- **1.** Counts v6 -> v7 equal (parent_id 587, caption_of 135, continues_from 28, docling_ref 9,336); addressing fields unchanged; only image fields, `image_margin_pt`, `cell_boxes`/cells (34 tables), `caption_text` (7) changed; cell text, spans, verified identical in all 173 tables; map cells = tables_v8 cells.
- **5.** Words 0 of 116,684 wrong; sampled cells with a text layer 0 of 133 wrong; all new boxes inside the table l/t/r/b and grid_box. New cell boxes: 1,134 of 1,377 (ruled_lines 146, ocr_words 955, row_col_lines 33), **243 without a box** (18 empty cells), matches item3_cell_boxes.md. 474 boxed cells of 11 tables viewed: ruled_lines 73/73 right on 5039; ocr_words right in nearly all (about 3 wrong of ~330) but cover only the matched words (multi-line cells partly); **row_col_lines about half wrong (~17 of 33; in 965, 1031, 9381, 9380 (5,3), 8809)**; 8 new boxes overlap by more than 3 pt (866 (0,3)/(0,4); 965 (4,6)/(5,6), (4,7)/(5,7), (5,2)/(5,5), (9,1)/(9,2); 1031 (0,6)/(0,7), (5,5)/(6,5); 9381 (4,2)/(4,3)). About 2% of the new boxes are wrong. Inherited: p56 1215, p266 5363, p296 6041 (cells outside l/t/r/b), landscape p4-8 boxes.
- **6.** 62 of 63 are a list marker at line start versus end (p16 x28, p284 x21, p222 x10, p88 x3); the 63rd is p9 index dots. 0 in non-excluded regions.
- **8.** Crops that still hold neighbouring words = the 12 listed in changes12.json; slivers at the top edge of 1821 and 5380.
- **C12 (first run).** 22 cuts inside row groups, all above 384 tokens with overhead by the tester's estimate (borderline: 8276/8429 rows 6-14 (392), 8274/8427 rows 26-34 (398)). Failure: in 9382 (p410), 9383 (p414), 9384 (p424) the sub-heading row "Paediatric antibiotic dosage and route" was the last row of a part and the paediatric doses were in the next part without it (s45_infectious_endocarditis_0011->_0012, _0034->_0035, s46_infectious_endocarditis_0033->_0034).
- **C13.** s26_snake_bites_0003/_0004 had a second caption line starting with "•".

## Cell boxes of the 34 image tables
1,134 boxed, 243 not (18 empty cells). ruled_lines (5 tables) exact; ocr_words locate the cell but are word unions; row_col_lines are approximate and about half wrong. The boxes locate a cell; they are not usable to crop it exactly.

## Re-judged chunks (model judgement)
| chunk | verdict | what was checked |
|---|---|---|
| s36_chronic_heart_failure_0017 | right (was wrong) | p353: title above the table, 5 rows (I/A x4, I/B) right, sacubitril/valsartan once |
| s04_shock_0026 | right (was wrong) | p56: heading and "i. Septic shock" above the table, heading not repeated |
| s45_infectious_endocarditis_0012 (9382 part 2 of 3) | wrong, major (label lost) in the tested version | the paediatric label was in part 1; same in _0035, s46_..._0034. **Fixed afterwards, see re-test.** |

## Remaining errors (first run)
1. C12 stranded "Paediatric" label (fixed afterwards). 2. C6 s46_infectious_endocarditis_0043 footnote-only part (the footnote ends mid-sentence in the print: inherited). 3. C13 "•" captions (fixed afterwards). 4. Test 5: 243 cells without a box, 8 overlaps, unreliable row_col_lines boxes. 5. Test 8: slivers at the top edge of crops 1821 and 5380. 6. Test 10: section-start pages not viewed by eye; test 14: p104, p150, p176 drawn, not viewed.

## Known limits that remain (inherited or documented)
Cells outside l/t/r/b (p56 1215, p266 5363, p296 6041); p4-8 landscape boxes; 243 image-table cells without a box and approximate ocr_words / row_col_lines boxes; 63 excluded contents lines with the number after the text; 12 figures with a word cut by the picture box; unresolved mentions 2307 and 8636; image-only tables 6043, 6051, 9275 without a caption; 14 figure chunks with an OCR-derived title; chunk ids not monotone in reading order (s50 0016 removed, gaps); footnote-only last part of table 8423 (s46_infectious_endocarditis_0043); the printed header copy inside s50 9273/9277 parts; part boundaries inside row groups in 9273/9277 and the endocarditis tables where the group exceeds 384 tokens with overhead.

## Not tested
Clinical correctness (no clinician); errata rows individually against page images (p43, p252, p284 only); endocarditis image-table copies 8276, 8280, 8420, 8427, 8429, 8432 and ~20 other image tables by eye; not all 56 pages with another order than Poppler; cell boxes of 451, 971, 974, 9022, 6052, 389, 9379 drawn but not viewed; C9 sheets 2 and 6 not compared with the page image; figure OCR correctness and classes, overlap sentences, embed_text quality, errata_ids on chunks, Khmer text, scanned p4-8 pages; Tesseract boxes were used as stored (not re-run).

## Re-test after the chunk fixes (two further independent testers; reports transcribed by the builder; logs in `retest/`, `retest2/`)
The first run found C12 (stranded "Paediatric ..." sub-heading rows) and C13 ("•" on 2 snake captions). Fixes in chunk_v5.py: sub-heading / label rows never end a part (they move to the next part), the nearest sub-heading row is repeated at the top of a part that starts below it; markers stripped from shown figure child text. Retest 1 (intermediate file) found 15 more cuts where the next part started with dose rows whose Adult/Paediatric sub-heading was in the previous part; fixed again; **retest 2 tested the final `chunks_v5_256.jsonl` (the file in the release; 23 chunks differ from the first-run file; ids identical).**

| # | result on the final chunks (retest 2) |
|---|---|
| C1 | PASS (8,408 regions) |
| C2 | PASS with the documented list: 9 regions whose only missing text is a bullet glyph (3444, 5885, 5365, 5375, 6025, 6029, 6451, 6453, 6461); 0 cells missing |
| C3 | PASS (max 384 text tokens, embed <= 512) |
| C4, C5 | PASS |
| C6 | FAIL minor, inherited: table 3157 (continued, no header, header_from None) and s46_infectious_endocarditis_0043 (footnote-only last part of 8423) |
| C7, C8, C9 | PASS (C8 with the same remarks) |
| C10 | PASS (1,156 unchanged, 52 modified, 2 removed; ids unique) |
| C11 | PASS (21 pattern hits = source credits) |
| C12 | PASS: 0 stranded labels or sub-headings (retest 1: 15), 0 label-only / header-only chunks; 22 cuts inside row groups, all justified (group + header + label > 384 tokens) |
| C13 | PASS (0 marker captions, 0 repeated titles) |

Page-image judgement (model) of 32 chunks of tables 9382 (3 parts), 9383 (7 parts), 8274, 8276, 8280, 8420, 8427, 8429, 8432, 9384: **right**, every row once, labels with their rows, repeated sub-heading rows identical to the printed rows, no part over 384 tokens. Re-judged earlier: s36_chronic_heart_failure_0017, s04_shock_0026 right. Not viewed: p411/p421 (8269, 8423; unchanged), the 2 snake chunks (one glyph).
Remaining minor weaknesses (documented): parts that start inside a NVE/PVE group repeat the parent heading and the Adult/Paediatric row but not the group's intro sentence ("In patients with PVE due to ..."), so a part may not say whether paediatric rows belong to NVE or PVE (no number or label lost); small parts of 1-3 rows; s04_shock_0025 (Notes row alone under the caption).
