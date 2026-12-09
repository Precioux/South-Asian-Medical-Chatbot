# Test v4 (tests 4, 5, 6) on map_filled_v5, tables_v6, page_text_v10, figures_v1

Independent re-run. Scripts: `scripts/` (adapted from test_v3, re-pointed to v5; engines pdfium + Poppler, not PyMuPDF; the only PyMuPDF use was to re-check the p435 superscripts). Logs `t0*.log`, CSVs `t0*.csv`. Seeds: 20261208 (words), +1 (cells), +2 (figures).
Consistency checked first: page_text_v10 text equals map v5 text on every text region (0 diffs; v10 has 9377 regions, the map 9396 = 19 table splits/new tables); tables_v6 cells equal map v5 cells (0 diffs, 173 tables); addressing fields of tables identical.

## Pass / fail

| # | test | result |
|---|---|---|
| 4a | no private-use chars, no U+FFFD, NFC, no stray control chars (202,113 strings in map v5) | **FAIL (strict)**: 32 strings with "\n" in `ocr_text` of figures (search-only field, multi-line OCR). Everything else clean. Also `out/excluded.csv`: 1 line not NFC (region 6150, p301, "Médecine"). errata_v3 and excluded_protected: clean |
| 4b | superscripts: ^ only where PDF has a superscript span | **PASS**: 118 pdfium spans, 116 carry ^; the 2 "misses" (p336 6749, 6772, math-italic letters) do have ^ (my NFKC compare was the cause). 5 ^ words that pdfium sees no span for (p336 2, p435 8630 x3: `^Δ`, `^s`, `^†`) are real superscript spans (PyMuPDF flags=5). p72/74/75/280 10^9 correct |
| 4c | no unmarked power of ten anywhere | **FAIL**: p282 table 5717, legacy field `words_inside.words[].text` still has `>50x109`, `>150x109/L`, `>100x109` (the cells themselves are correct, `10^9`) |
| 5a | 200 sampled words vs PDF | **PASS** 0/200 |
| 5b | ALL 116,684 words vs PDF (chars in the box) | **PASS** 0 mismatches |
| 5c | 200 sampled boxed cells | **PASS** 0/200 |
| 5d | ALL boxed cells (non-image tables) contain their words | **FAIL** 1: p341 table 6871 cell r1c1 "1-2 min": box also holds a stray "n" (the clipped glyph of the neighbour "Ons et of actio n") |
| 5e | cells inside table box | grid_box: **PASS** (0). l/t/r/b: **FAIL** 4 cells: p56 1215 r2c0 (52.4 pt, Notes row), p266 5363 r12c2 (3.7 pt), p296 6041 r0c0 and r0c1 (21.1 pt, the added "1. Oxygen" row). Cause: l/t/r/b kept unchanged by Rule A; grid_box holds them |
| 5f | cells of one table overlap <= 3 pt | **PASS**: 0 overlaps > 1 pt |
| 5g | regions on the page | **FAIL (probably artefact)**: p4-8 regions 32, 35, 38, 40, 42 are 841.9x595.2 (scans stored landscape) vs PDF page 595x842 as pdfium reports; all other regions inside |
| 5h | 50 figure crops (seed +2) vs fresh render of box+6pt | **PASS with caveat**: sizes within 2 px, median mean-abs diff 2.2/255, WebP vs PNG max 1.06; worst p166 3254 11.2 and p158 3178 6.0 (looked at as numbers only, not by eye) |
| 6a | word order inside every region/cell (11,309 containers, vs line-by-line geometry; pdfium stream agrees with geometry in all differing cases) | **PASS for content, FAIL for excluded regions**: 63 differ, ALL in `excluded` regions: 62 list items with the number moved to the END ("Pregnancy and heart diseases 21." vs printed "21. Pregnancy ..."; p16 x28, p284 x21, p222 x10, p88 x3) and 1 document_index (p9 region 46: page number "i" before the dots). 0 in indexed text, 0 in table cells |
| 6b | page reading order vs Poppler | 56 of 474 pages differ (list in `t06_page_order_differs.csv`); 0 cases where a later region lies wholly above an earlier one in the same column. I read the region order of flowchart pages 299, 336, 437, 438 as text lists: row/branch order is plausible. NOT every one of the 56 pages was looked at, and none as an image |
| 6c | continues_from / continues_to true continuations | **PASS**: 28 links read (start/end text of each); 12 text-sentence continuations and 16 table continuations all genuinely continue (e.g. 5717-type drug tables, 9382->8269, 8420->8423, 8280->9383, 8432->9384); continues_to / continues_from reciprocal, no bad link. Not searched: continuations that are missing |

## Remaining errors
1. p282 table 5717: `words_inside.words[].text` `>50x109`, `>150x109/L`, `>100x109` (missing ^). Stale field; cells OK.
2. p341 table 6871 cell r1c1: box contains a stray "n" glyph (text-layer clip) that belongs to cell [0,1] ("Ons et of actio n").
3. Cells outside l/t/r/b (inside grid_box): p56 1215 r2c0; p266 5363 r12c2; p296 6041 r0c0/r0c1.
4. 32 `ocr_text` strings (figures, e.g. p35 874, p38 880, p85 1821, p105 2156, p151 3059, p152 3061, p163 3242, p166 3253/3254, p178 3525, p194 3822, p217 4312, p220 4375, p224 4431, p237 4731, p245 4919, p263 5314, p267 5366, p291 5937, p306 6240, p310 6307, p311 6310, p327 6523, p331 6613 ...; full list `t04_bad_chars.csv`) contain newlines; p217 4312 and others hold raw model tokens (`<|box_end|>`, `<|ref_start|>`). Marked search-only.
5. Excluded regions with number-after-text order: p16 345-372, p284 (21), p222 (10), p88 (3), p9 46. Not indexed, but wrong order.
6. `out/excluded.csv` line for region 6150 (p301) is not NFC.
7. Known not re-tested here but visible in the data: tables with Khmer (p266) text-layer text differs from print; ocr_text unverified.

## Not tested
- p4-8 (scans, no text layer): no word/cell positions; page-bounds failure above is only the landscape/portrait mismatch.
- 1,377 cells in 34 tables have no box (image tables / reference grids): position of their text not checked against the PDF (and 1,377 are skipped in 5d).
- Figures: only 50 re-crops (pixel diff), no check that the box fits the picture, no check of the other 116 figures; sample images not viewed.
- Page reading order: the 56 differing pages were not each viewed as images; ambiguity of flowchart reading order is a judgement.
- Missing continuations (not a false link) were not searched. Superscript detection used pdfium size/raise heuristics (118 spans); subscripts not tested (none exist in this PDF per earlier notes - not verified).
- Rotated pages other than p4-8: none exist per page sizes, not checked beyond bounds.
