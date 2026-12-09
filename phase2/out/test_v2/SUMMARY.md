# Test of `out/map_filled_v3.jsonl` (tests 1-14), 2026-12-08

**Still NOT safe to show answers from.** The requested fixes are in. What remains: a Glasgow Coma Scale table whose printed layout pairs the wrong text with the wrong score, possible dose-unit misprints in the source, doses out of word order on p329, and no clinical review.

This run was done by the builder that made the fixes. It is **not independent**. Scripts: `out/test_v2/scripts/` (copies of the v1/v2 scripts), logs and figures beside this file.

| # | test | checked | failed | pass/fail | before (map v2) |
|---|---|---|---|---|---|
| 1 | file and schema | 9,395 regions, 474 pages | 0 | PASS | PASS |
| 2 | completeness (Poppler + pdfium) | 474 pages | 12 title words in no cell (p421), 1 stray "n" (p341); 0 number mismatches | FAIL (minor) | FAIL |
| 3 | numbers with units / signs | 2,201 pairs | 0 | PASS | FAIL (9) |
| 4 | characters, incl. underlined signs | 202,055 strings | 32 ocr_text with line feeds, 3 non-NFC, p282 `words_inside` "x109"; underlined left: 0 | FAIL (minor) | FAIL |
| 5 | positions | 200 words, 200 cells; all words and boxed cells; 50 figures | samples 0; all: 0 words, 5 cells, 12 overlaps, 5 cells outside their box | FAIL (minor) | FAIL |
| 6 | order and continuity | 11,306 regions/cells, 474 pages, 28 links | 29 regions with words out of order (plus 621 where only a list marker moved) | **FAIL** | FAIL |
| 7 | tables | 172 tables, 3,888 cells; by eye: all 34 `auto`, 12 random `reviewed` | header rows wrong on a few `auto`; 1 source-layout problem (p191) | **FAIL** | FAIL, critical |
| 8 | figures | 166 figures (automatic) | 0 | PASS | PASS |
| 9 | references and links | 1,304 links, 23 recorded mentions | 0 bad links; 3 unresolved; 1 mention not recorded | FAIL (minor) | FAIL |
| 10 | sections | 51 sections, 461 footers | 1 footer (p284, in errata) | PASS | PASS |
| 11 | excluded | 912 regions | 0 | PASS | FAIL |
| 12 | errata, duplicate_of | 29 rows | 0 | PASS | PASS |
| 13 | reproducibility | `apply.py` run again | 0 (3 files byte-identical) | PASS | PASS |
| 14 | visual | 12 pages (same as before) | p157, p340, p355 | FAIL | FAIL |

## Changes to the tests
- Paths point to page_text_v8 / tables_v4 / map_filled_v3.
- The test's own glyph table now reads the four Wingdings glyphs as ↑ ⇨ ☛ ☑.
- Test 1: a split table may have order = parent + 0.01, 0.02, ...
- Test 7: a split frame keeps l/t/r/b, so its words may be found in a sibling part.

## What was fixed (lists in `out/fix_v8_work/changes_*.csv`)
- **Tables:** 74 auto tables selected: 34 already right, 12 header rows only, 28 rebuilt. Among the 28: 20 had words moved between cells, 18 spans, 17 row/column counts, 15 header rows (as well), 7 were split into 17 tables (new ids 9385-9394), 1 false superscript (p435 indomethacin). A second sub-agent checked each: 73 agreed, 1 disagreed (p467 header rows; set to 1, and p465 to match). The checker could see the built grid, so agreement may be anchored. Verified now: reviewed 84, auto 34, false 29, reference 25.
- **Glyphs:** 55 changes: ↑ 3 words (p437), ⇨ 4 (p446-447), ☛ 29 (p447-456), ☑ 19 (p458, were bullets).
- **Links:** 5 false continuations removed (all confirmed on the page); p203 false "fig1" removed; "Table N": 12 mentions, 9 resolved; p237 "VIII." excluded.
- **Word order:** regions 1561, 1824, 2777, 5072, 6293, 9014 (p72, 86, 140, 253, 309, 452); p296 by the table rebuild.
- **Page order:** rewritten on p12, 167, 299, 334, 336, 340, 353, 408, 418, 437, 438, 439. `text_inside` of 10 flowcharts follows the new order.

## Remaining errors

### Clinically important
| page | where | problem |
|---|---|---|
| 191-192 | table 3797 / 3799 (`reference`, not in scope) | Glasgow verbal block: the printed Significance column slips one line. The grid copies the lines: score 3 "Inappropriate words" = "disoriented", 2 = "Random exclamatory words", 1 = "Moaning"; "No response or intubated" is alone on p192. **Do not show this table.** |
| 329 | regions 6574, 6580, 6581, 6606 | dose or target moved to the front of the line, e.g. "3-5μg/kg/min Inotrope drug: Dobutamine=" (printed: drug, then dose) |
| 454 | region 9051 | "(27.5mm/m^2)" stands before "patients with ascending aorta > 50mm" |
| 389 | region 7871 | "<1.5cm^2" before "3. Sever MS" |
| 243 | region 4874 | "(≤48h)" before "Rapid installation hyponatremia" |
| 341, 342 | tables 6871, 6873 | printed doses that look like unit misprints (esmolol, glyceryl trinitrate, nitroprusside in **mg** per minute where mcg is usual). Text kept as printed |

Possible source errors, 13 rows: `out/guideline_errata_candidates_v8.csv`. They are **not** in `guideline_errata.csv`. "Usual unit / usual value" there is my general knowledge, not checked against a reference. A clinician must decide.

### Word order (test 6), other regions
p103, 145, 176 (2), 244 (2), 245 (2), 303, 316, 318, 334, 336 (2), 340, 367, 385, 433, 472: mostly a raised or tall glyph (Na^+, K^+, footnote mark) sorted ahead of its line. Some of the 29 are harmless (contents dots, formula layout). Full list: `t06b_classify.log`, `t06_inregion_order.csv`. These were outside the pages named for this step.

### Tables
- Header rows: p49 1068 and p266 5363 print a header row but have 0. p410 8262 and p420 8416 arguably the same. p295 6013 has a second header row mid-table that cannot be marked.
- p468 9279: an empty last column is missing.
- p266: Khmer cells unverified (broken text layer). p421 8423: title words outside the grid.
- Cell boxes: p287 5837 two point cells (printed half a line off; paired by order), p297 6043 last row (box boundary cuts "Dobutamine"; text right), overlaps p266 and p458.
- Titles and footnotes outside the grid (p81, 175, 181, 273, 296, 430); the split parts of p287 and the second table of p325 have no title or caption.
- Layout lost: p333 6650 indentation under ABPM; p295 6026 group labels only on the first row.
- p157 3157 and p297 6043 continue a table without `header_from` (no header row is printed).

### Links and references
- Missing true continuations, not added (not requested): p49→50 (1070→1072), p56→57 (1220→1222), p465→468 (9273→9275→9277→9279). The column header of the last chain is split across pages; the bottom grey rows are header halves, not drug data.
- Unresolved mentions: p116 "Table 6" and p436 "table 2" (no table with that number found), p315 "Table 1" (its caption, region 6345, is not linked to table 6344).
- p395 "(Table 3)" has no `refs` entry.

### Pages and figures
- p12: region 36 holds "Hemoglobin", "Hemoglobin A1c" and the meaning of NSAIDs together; order cannot fix it.
- p340: flowchart regions join lines of neighbouring boxes.
- p355: damaged in the PDF itself; drug labels are images.
- p157: the picture box includes a heading.

### Left on purpose
- Decorative list markers stay "•": Wingdings envelope (52), diamond (19), small square (14), clock face (41), and SymbolMT bullets. Only glyphs that carry meaning were decoded.

## Not tested
- Cells of image tables against their images (29 tables, unverified).
- The 72 `reviewed` tables outside the sample of 12 were not looked at again after the checkers.
- The `spec` → `built` table step and the earlier builds were not re-run for reproducibility.
- Eye parts of tests 8 and 10 (figures, section starts) were not repeated.
- Page order beyond the 12 named pages and the automatic comparison.
- Underlined signs inside pictures; `out/figures_comparators_to_check.csv` is still open.
- Accuracy of ocr_text; text of the scanned p4-8; missing tables.
- Part 1 outputs (chunks, translations, Q&A, vectors) were not regenerated or searched for the errors fixed here.
- **No clinical review.**
