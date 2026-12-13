# Test v3 summary (independent tester; files: map_filled_v4, tables_v5, page_text_v9, figures_v1, guideline_errata_v2, excluded*.csv)

Scripts, logs and figures: out/test_v3/scripts, out/test_v3/*.log, out/test_v3/figs. Scripts are adapted from test_v2 (paths changed to v4/v5/v9; engines Poppler + pdfium, PyMuPDF only for spot checks). Sampling seeds 20261208-20261211.

## Pass / fail

| # | test | checked | failed | result |
|---|---|---|---|---|
| 1 | File, schema, Rule A/B | 9,396 map lines, 173 tables, 9,377 text lines; link counts vs v3/v4/v8 | 0 schema failures; 0 lost ids/fields; 0 bad links; counts equal (docling_ref 9336, parent_id 587, caption_of 135, continues_from 28, continues_to 16). Notes: 63 `order` values in page_text_v9 (p340) differ from the map (map is newer); tables file has own schema (box/captions) | PASS |
| 2 | Completeness (Poppler + pdfium) | 474 pages, 116,684 words, all chars/numbers | 0 missing/duplicated chars on both engines except p341 6871 extra "n" (printed text is clipped, "Ons et of actio"; known); numbers 0 diffs; 12 words outside cells (p421 8423 title line) | PASS |
| 3 | Numbers with units/signs | 2,201 pairs; 558 comparators; 4 underlined signs | 0; 0 not located; 4/4 underlined `>=` converted in all 3 files | PASS |
| 4 | Characters | 202,113 strings | 0 PUA, 0 U+FFFD, 3 strings not NFC (p301 region 6150: "Médecine", "Collège" decomposed); 32 control chars are only newlines inside OCR text. Superscripts: 116 of 118 pdfium superscript spans carry `^` (the 2 others are math-italic p336, fine); p435 8630 "daily^s" not confirmed by a clean superscript span | FAIL (minor, 1 region) |
| 5 | Positions | 200/200 words sample, all 116,684 words, 200 cells sample, all 2,518 boxed cells, 50 figure recrops | words 0; cells: sample 0, all 5 mismatches (p287 5837 r11-12 c1; p297 6043 r5 c0-1 (box cuts "Dob|utamine"); p341 6871 [1,1]); geometry: p266 5363 11 overlapping cells, cells outside region box p56 1215, p266 5363, p296 6041; 1,377 cells in 34 image tables have no box (by design); figures size/diff ok | FAIL (5 cells + geometry) |
| 6 | Order and continuity | 11,309 containers; 474 pages order vs Poppler; 28 continues_from links; 18 pages drawn | in-region: 618 containers differ from printed order, 617 only a list marker at the END of the text instead of the start (555 non-excluded regions: "o" 319, "-" 132, "▪" 81, "■" 12, "➢" 6, "●" 4, "❖" 1; 62 excluded p16 contents lines with the number at the end, e.g. "Shock 4."), 1 contents line p9 46. Page order: 56 pages differ from Poppler, strong inversions p438 (11, flowchart boxes 8703-8707 before 8696-8701). Continuations: links reciprocal, those looked at true | FAIL |
| 7 | Tables | 173 tables structurally; 15 random reviewed viewed (all right); 9 of 29 unreviewed image tables viewed (389, 451, 9380, 867, 965, 971, 974, 3189, 3300: right); 25 reference tables vs reference set (24 equal, p296 6041 differs only because the map has the "1. Oxygen" row the reference lacks); 6 duplicate image tables (p410/420, 411/421, 412/422, 413/423, 413/423, 414/424) cell for cell identical; 5 show_image_only tables have existing table_image files (checked, byte-identical on rebuild) | 0 of 24 viewed wrong. 20 of 29 unreviewed image tables NOT viewed. 13 words in boxes but in no cell (p266 5363 1, p421 8423 12). Print misalignment confirmed by eye on p191 3797, p192 3799, p297 6043 | PASS with gaps |
| 8 | Figures | 166 figures: image files, classes, captions; 10 sheets of 20 random pictures, 8 of 20 viewed | 0 missing/unreadable files; caption defects below | PASS with defects |
| 9 | References and links | 96 mentions, 1,304 links | 0 bad links; 5 mentions not resolved (below) | PASS (5 unresolved refs) |
| 10 | Sections | 51 TOC entries vs sections.json vs map; 461 footers | 0 mismatches; printed = PDF-13 on all pages except p284 (footer prints 288; page is 271; known document typo, in errata); starts of all 51 sections found at the top of their page by text (0 start failures); 13 section-start pages NOT looked at by eye | PASS |
| 11 | Excluded | 912 excluded regions | 0 tables excluded; 3 tables after REFERENCES kept (p324 6496, p325 6499, p402 8084); 4 clinical-number hits are only reference list lines; hidden text 4730 (p237), 373 (p16) excluded; excluded.csv lacks 4730 (1 row fewer than map, intended by "hidden") | PASS |
| 12 | Errata | 36 rows | row "p453 table 9275": page column is the PRINTED page (PDF p466), other rows use PDF pages; 3 printed strings checked by pdf text only partly (p194 "GCS = 9-163", p252, p443 are image/OCR tables, not in text layer; not looked at by eye); duplicate_of links valid (9384->9383 table, 8434->8282 picture); printed text never changed (page_text diff = 32 regions, all word-order/glyph fixes, no clinical change found in checks) | PASS with 1 error |
| 13 | Reproducibility | apply9.py into empty out/test_v3/repro_empty | page_text_v9, errata, 5 images byte-identical; map_filled_v4 and tables_v5 differ only in the `table_image` path string (builder writes the output folder into the path; after replacing it, identical) | PASS (with path caveat) |
| 14 | Visual | 18 pages drawn and viewed: p191, 192, 297, 298, 329, 341, 342, 466, 467 (printed 453/454), 389, 243, 104, 150, 176, 70, 92 (+167, 270 drawn not viewed) | no box/placement fault on text pages; defects listed below | PASS with defects |

## Remaining errors (page, id, what)

1. Print misaligned and not repairable (known, flagged show_image_only): p191 3797 + p192 3799 (Glasgow verbal Significance one row off; score 1 text on p192); p297 6043 (items 8/9 merged, "9." without name); p298 6051 (GP IIb/IIIa); p466 9275 (vasodilators FDA letters). Flags present; I confirmed by eye on 191/192/297. p467 table (Warfarin... printed 454) looks aligned but was only looked at, not checked cell by cell.
2. In-region word order: 555 non-excluded list regions carry the bullet glyph at the END of the text ("Tuberculosis o", "Family history: o", p428, 430, 433, 442, 462, 469, 472, 473, 474 and ~110 other pages). 62 excluded p16 contents lines have the item number at the end. A number marker is never moved in content, only bullets.
3. p438 regions 8703-8707 (flowchart boxes) ordered before 8696-8701 although printed below; p438 order wrong for 11 pairs.
4. Cell boxes wrong: p297 6043 r5 (box splits "Dobutamine"), p287 5837 r11-12 col 1, p341 6871 [1,1] (clipped glyph "n" stays), p266 5363 (Khmer, overlapping cells, 3 overlaps > 3 pt), p56 1215 and p296 6041 cells outside region box.
5. Words in no cell: p421 8423 title "Recommendations for antibiotic treatment of infective endocarditis due to Staphylococcus spp" (12 words) and p266 5363 (1).
6. Not NFC: p301 6150 "Médecine", "Collège" (decomposed accents in the PDF).
7. Figure captions: p293 5983 and p330 6610 (`text_layer` captions whose text is on the next page: "Fig. 1 ..." printed on p294, "Fig. 2 Dyspnea work-out algorithms" printed on p331); weak "heading" captions e.g. p158 3178 "b) Advanced airway adjuncts" for photo F, p271 5442; 33 `in_image` titles not in the text layer (OCR only); 124 pictures have ocr_text marked unverified/search_only, with loops/control tokens (p217 4312 contains `<|box_end|>` tokens; repetition loops on ~20 pictures, e.g. p59 1240, p142 2817, p263 5314). OCR text must not be shown as content.
8. References not resolved: p116 2307 "Table 6" (map: unresolved), p315 6343 "(Table 1)" not linked to caption 6345, p395 7958 "Table 3", p436 8636 "table 2", p90 1890 / p298 6051 / 6052 / 315 6345 captions with no refs entry (captions, benign).
9. Errata p453 row: page column printed number, should be 466 (inconsistent with PDF page used elsewhere).
10. p435 8630: "daily^s" has a superscript mark without a superscript text span at that position in rawdict (flags only); "25 to 50 mg orally" has flag 5 but no mark: unclear which is right, not resolved by eye.
11. Clinical doubts already in the errata and not resolved without a clinician (kept as printed): esmolol "50-300 mg/kg/min" p341, glyceryl trinitrate "5-200 mg/min" and nitroprusside "0.3-10 mg/kg/min" p342, NEWS-2 respiratory ">= 75" p43 vs ">= 25" p252, ceftriaxone without "/day" p411/413/414/421/423/424, "GCS = 9-163" p194, p299 "<2H" vs p297 "<24H". The printed text is preserved; the app must not present them as correct.

## Most serious (top 10)
1. Misaligned print tables p191/192 (Glasgow verbal), p297 6043, p298 6051, p466 9275: a line-by-line reading gives wrong dose/score pairings; protected only by the show_image_only flag (not verified that any consumer honours it).
2. 20 of 29 unreviewed image tables (e.g. p410-p424 endocarditis dose tables, p443 8809, p452 9022, p304 9381, p379 7668) were not viewed by me and carry cell verified=false; drug-dose content.
3. Printed errors in dose tables kept as printed (ceftriaxone "/day", esmolol/nitroglycerin/nitroprusside units, NEWS-2 >=75): no clinician review.
4. 555 list regions have the bullet at the end of the text (search/display noise; not numbers).
5. p438 flowchart box order (11 inversions).
6. p297 6043 cell boxes cut words ("Dob|utamine"); p287 5837 cell boxes mismatched; p266 5363 overlapping cells.
7. p421 8423 title words outside any cell; text 12 words.
8. Figure OCR text (124 pictures) is unverified and contains loops and model control tokens; 2 figure captions point to the next page.
9. Unresolved "Table N" mentions (p116, p315, p395, p436).
10. Errata page column inconsistent (p453 = PDF 466); 3 non-NFC strings on p301.

## Not tested / limits
- Page-order check: 56 pages differ from Poppler; I viewed only the 18 pages above, not every differing page (e.g. 3, 11-13, 18, 24-26, 64, 67, 79, 90, 103, 107, 137, 146, 158, 167, 171, 173, 177, 179, 199, 207, 221, 234, 256, 274, 283, 294, 299, 305, 334, 336, 339-340, 343, 346-348, 353, 355, 364, 366, 377, 383-384, 408-409, 418, 428, 437-439 were not viewed).
- Section starts: text-based check on all 51; the 13-page visual check was not done.
- Image tables not viewed: 5039, 6051, 6052, 9381, 7129, 7668, 7803, 9382, 8269, 8274, 8276, 8280, 9383, 8420, 8427, 8429, 8432, 9384, 8809, 9022 (the six p410-424 pairs are identical to each other cell for cell, which says only that copies agree). Sheets were rendered (figs/img_*.png).
- Errata: p194, p252, p443, p355 printed strings were not viewed on the page image; only text-layer/OCR presence. Row text for 36 rows was matched against map text, not each against the image.
- Figures: 8 of 20 sampled pictures viewed (fig20_0, fig20_2).
- No check of whether "other tables show the same misalignment in print" beyond looking at p467 and the 15 reviewed tables.
- Rule B for page_text_v9 vs v8, tables_v5 vs v4, map v4 vs v3 done; the previous versions were not independently verified.
- Underlined-sign locations come from the existing fix_v7_work/detect.json (re-detected by earlier test, not re-derived here).
- No clinical review; Khmer p266 text not read.
