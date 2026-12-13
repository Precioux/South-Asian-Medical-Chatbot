# Test of `out/map_filled_v2.jsonl` (step 5 plan, tests 1-14), 2026-12-08

**Still NOT safe to show answers from.** The four ">=" that were stored as ">" are fixed. Ten tables labelled `verified: "auto"` are still wrong, three up-arrows on p437 are still bullets, and nothing else was fixed.

First run (on v1): `SUMMARY_v1.md`, `REPORT.md`. This run: `v2/` (scripts, result files, figures). The first run's tester was a separate sub-agent; this run was done by the builder that made the sign fix, with the same scripts changed as noted below.

| # | test | checked | failed | pass/fail |
|---|---|---|---|---|
| 1 | file and schema | 9,385 regions, 474 pages; p4-8 separately (13 regions) | 0 | PASS |
| 2 | completeness (Poppler + pdfium) | 474 pages | p437 arrows; 16 words in no cell; 0 number mismatches | FAIL |
| 3 | numbers with units / signs | 2,201 pairs, 558 < > signs | 9 pairs split or separated | FAIL |
| 4 | characters, incl. underlined signs | 201,550 strings; 4 underlined signs in 3 files | 32 ocr_text with line feeds, 3 non-NFC, 1 cell with false superscripts; underlined left unconverted: 0 | FAIL (minor, except p435) |
| 5 | positions | 200 words, 200 cells, 50 figures; also all words and boxed cells | sample: 0 words, 2 cells, 0 figures; all: 1 word, 12 cells; 30 overlapping cell pairs | FAIL |
| 6 | order and continuity | 11,213 regions/cells, 474 pages, 33 links | 656 word orders (622 only list markers); 12 pages; 5 false links; 2 more column mismatches | FAIL |
| 7 | tables | 162 tables, 3,816 cells; first run: 15 random auto | **10 tables with serious errors**; sample 5/15 wrong | **FAIL, critical** |
| 8 | figures | 166 figures (20 by eye in first run) | 0 | PASS |
| 9 | references and links | 1,293 links, 24 mentions | 0 bad links; 5 mentions unresolved; "Table N" not recorded | FAIL |
| 10 | sections | 51 sections, 461 footers | 1 footer (p284, in errata) | PASS |
| 11 | excluded | 911 regions | hidden "VIII." (p237) counted as content; no table or clinical number excluded | FAIL (minor) |
| 12 | errata, duplicate_of | 29 rows | 0 | PASS |
| 13 | reproducibility | v1 rebuild; sign fix applied again to v7 / v3 / v2 | 0 (all byte-identical) | PASS |
| 14 | visual | 10 pages + p333, p335 | p157, p296, p340, p355 (p333, p335 now right) | FAIL |

## What changed in the tests
- Test 1: `text: null` on the scanned p4-8 is expected. Checked separately: all 13 regions are pictures, `page_scanned` true, language km (p4-6) / en (p7-8), 0 words, excluded as front pages.
- Test 2: a raised run `a^b` now matches the other extractor's "ab" or "a b". Number mismatches left after that: **none**.
- Engines: they read ">" at the 4 underlined glyphs, so those 4 positions are replaced by ">=" on the engine side (tests 2, 3, 5).
- Test 4: underlined signs searched twice (drawn lines: `fix_v7_work/detect.py`; rendered page with pdfium: `v2/scripts/t03b`). Both find the same 4, all converted in page_text_v7, tables_v3, map_filled_v2.
- The 2 superscript "misses" in test 4 (p336 math-italic letters) are a limit of the test; the map has the `^`.

## Real errors

### Fixed in this step
| page | table | was | printed and now |
|---|---|---|---|
| 333 | 6651 r6c1, r6c3 | >180, >110 (grade 3 hypertension) | ≥180, ≥110 |
| 333 | 6651 r7c1 | >140 (isolated systolic hypertension) | ≥140 |
| 335 | 6710 r6c1 | CKD grade >4 | CKD grade ≥4 |

List with line boxes: `out/underlined_signs.csv`. No underlined "<", "+" or "=" exists in the text layer.

### Open: tables (`verified: "auto"`), each looked at on the page image in this run
| page | table | what is wrong |
|---|---|---|
| 157 | 3157 | "Mouth to stoma" moved from the Circulation row to the Defibrillation row |
| 287 | 5837 | TIMI STEMI score: items grouped into wrong rows; points do not line up with items (the 3 of SBP<100 is in the next row); mortality 7.3 and 12.4 separated from their scores, so score/percent pairs are wrong |
| 296 | 6030 | two independent side-by-side tables merged: TIMI risk factors paired with unrelated score/event rows |
| 296 | 6032 | GRACE table scrambled: signs, numbers and categories in wrong cells |
| 297 | 6043 | "If no contre-indication" (ACE/ARB) moved into the Betablocker cell; items 8-11 broken |
| 297 | 6049 | high / intermediate / low risk criteria merged into one cell; "Invasive (<72H)" and "Noninvasive test" merged; 4 words ("heart failure", "intervention", "surgery") in no cell |
| 406 | 8144 | merged "Orthopedics / Hip-Knee / Hip Fracture" cell split: LMWH shown for "Orthopedics", rivaroxaban for hip/knee |
| 435 | 8630 | indomethacin dose written as superscripts ("^25 ^to ^50 ^mg"); last colchicine row split |
| 461 | 9197 | VTE prophylaxis: criteria and management interleaved across rows; two columns merged |
| 466 | 9275 | "sildenafil)" moved into the "Diuretics" section row |

Smaller structure/header errors (first run, not re-viewed): p49 1070, p269 5392, p273 5501, p290 5908, p465 9273.

### Open: the three flags you asked about
- **p287** (table 5837, test 5 cell flags): real error, critical. See above.
- **p437** (test 2/5): real error, and larger than first reported. The page prints an up-arrow 4 times (Wingdings3 U+F08B); only one is stored as "↑". Region 8657 "•Y, ↑X" should be "↑Y, ↑X"; 8665 "•Pericardial thickness" should be "↑Pericardial thickness"; 8675 "•ventricular" should be "↑ventricular". "Increased" is lost in all three.
- **p80 to p81** (continued table, tests 6/7): real error in the link only. 1716 is the WFNS grade table and 1730 the ICH score, each with its own title; `continues_from` / `continues_to` should not exist. Both grids match the print.

### Open: other
- Number separated from its sign or unit by word order: p72 (75 × 10^9), p86 (≤8), p140 (2 mg), p253 (≤180), p296 (≤108, >3), p309 (0.75 mg), p452 (>27, ≥50).
- False continuation links besides p80: p85→86, p157→158, p190→191, p456→457 (first run).
- Page reading order wrong: p12, 167, 299, 334, 336, 340, 353, 408, 418, 437-439 (first run).
- p355: damaged in the PDF itself; drug labels are images, so no text.
- p447-456 pointing-hand glyph written as "Ε"; p446-447 an arrow glyph written as a bullet (first run).
- References: "Table N" mentions have no `refs`; p203 false "fig1" from a URL.
- p282 table 5717 `words_inside` still has unmarked "x109" (cells are right). p237 hidden "VIII." not excluded.

## Part 1 outputs (read only, not changed)
`out/part1_threshold_errors.csv` (81 rows, 18 file/item pairs):
- chunks: `s35_hypertension_0003`, `_0011` (256 and translated en/km/lo/vi); `_0002`, `_0008` (512); blocks `chunk_00929`, `chunk_00935` (3 unified_output files).
- Q&A (all 3 banks): **`s35_hypertension_0003_q03` answers "greater than 140" in en, km, lo and vi; the guideline says ≥140.** `s35_hypertension_0011_q00` has ">4" in its evidence quote only.

Found on the way (not thresholds, so not in the CSV): Part 1 chunk `s48_constrictive_pericarditis_0017` (Chandra) has "¹" where p437 prints "↑" ("¹Pericardial thickness"). Its Q&A item `_q05` lists "pericardial thickness" without "increased"; `_q03` is garbled.

## Pictures: for a person to check
`out/figures_comparators_to_check.csv` (49 pictures). The shape search found ≥ / ≤ printed inside 13 pictures (seen on a contact sheet; p456 reads "15≤ minutes", check meaning). 9 of those have fewer ≥ / ≤ in their OCR/figure text than the picture shows (p35, 60, 97, 330, 331, 353, 415, 425, 444). 33 more pictures have "<" or ">" in their text but no shape was found: not looked at.

## Not tested
- Cells of image tables against their images (except errata items and p414/p424).
- The 1,377 cells without boxes (positions).
- The 108 auto tables cell by cell: only a 15-table sample plus the suspicious ones. The table error list is a lower bound; header rows not checked systematically.
- Page order on pages that agree with Poppler; flowchart order beyond thumbnails.
- Eye parts of tests 6, 8 and 10 were not repeated on v2 (v2 differs from v1 only in the sign characters; automatic results for tests 6, 7, 9, 12 are identical to the first run).
- Underlined signs inside pictures: the shape search has unknown misses; pictures without a hit were not all looked at.
- Other ways a sign can be drawn (for example a ">" and a line both as vector shapes, with no text-layer glyph).
- Part 1: only the four thresholds (plus the p437 chunk noticed). The wrong tables above were not looked up in Part 1; search indexes and vectors were not examined.
- Accuracy of ocr_text; text of the scanned p4-8; missing tables or links. No clinical review.
