# Step 5 test summary: `out/map_filled_v1.jsonl` (2026-12-08)

**The file is NOT safe to show answers from yet.** It builds reproducibly and loses no text-layer characters, but some tables labelled `verified: "auto"` are wrong and four ">=" are stored as ">". Nothing was fixed after testing. Tester: a separate sub-agent (pypdfium2 + Poppler); details in `REPORT.md`, `t*.csv`.

| # | test | checked | failed | result |
|---|---|---|---|---|
| 1 | file and schema | 9,385 regions, 474 pages | 13 (text null, excluded scans p4-8) | FAIL, minor |
| 2 | completeness | 474 pages | 1 wrong glyph, 16 words in no cell, symbol substitutions pp447-458 | FAIL |
| 3 | numbers with units / signs | 2,201 pairs, 558 < > signs | 9 pairs separated, 4 ">=" stored as ">" | **FAIL, critical** |
| 4 | characters | 201,550 strings | 3 non-NFC, 1 cell false superscripts, line feeds in 32 ocr_text; 0 private-use / U+FFFD | FAIL |
| 5 | positions | 200 words, 200 cells, 50 figures | sample: 0 words, 2 cells, 0 figures; all boxes: 30 overlapping cell pairs, 5 off page, 5 outside table | FAIL |
| 6 | order, continuity | 474 pages, 33 links | 12 pages wrong order, 5 false links, 656 regions/cells word order (622 only list markers) | FAIL |
| 7 | tables | 162 tables; 15 random auto | **5/15 wrong content or structure (33%), 7/15 any error**; 7 more serious ones outside the sample | **FAIL, critical** |
| 8 | figures | 166; 20 by eye | 0 | pass |
| 9 | references, links | 1,293 links, 24 mentions | 0 bad links; 5 mentions unresolved; "Table N" not recorded at all | FAIL |
| 10 | sections | 51 sections, 461 footers | 1 footer (p284, known) | pass |
| 11 | excluded | 911 regions | no table or clinical number excluded; hidden "VIII." p237 counted | FAIL, minor |
| 12 | errata, duplicate_of | 29 rows | 0 | pass |
| 13 | reproducibility | 2 runs | 0 (byte-identical; sha256 in REPORT.md) | pass |
| 14 | visual | 10 pages | p157, p296, p340, p355 | FAIL |

## Failures that matter
1. **Wrong tables marked "auto"** (inherited from tables_v2, never reviewed by eye): p157 ("Mouth to stoma" in the wrong row), p287 TIMI score scrambled, p296 GRACE scrambled and two tables merged, p297 risk levels and drug cells mixed, p406 VTE drugs re-associated, p435 dose written as superscripts, p461, p466. Also structure/header errors p49, p269, p273, p290, p465. This is a lower bound.
2. **">=" stored as ">"**: p333 blood-pressure grades (>=180, >=110, >=140) and p335 (grade >=4). The ">" is printed with an underline.
3. **p437**: an up-arrow became a bullet ("•Y, ↑X"), losing the direction.
4. **Number cut from its sign or unit by word order**: p72, p86, p140, p253, p296, p309, p452; similar reordering on p329.
5. **False continuations**: p80->81 (two different scales), p85->86, p157->158, p190->191, p456->457. Column counts differ p296->297, p460->461.
6. **p355**: the drug labels are images only (no text in the map); "/ 50 ms" region has no damage flag of its own.

Checked again by the builder against the page image: p287, p333, p437 (all confirmed).

## Step 5 build (builder's own counts)
9,377 regions kept + 8 table regions; 116,684 words placed once (16 in no cell: p297, p421); excluded 911 (list `out/excluded.csv`); 3 tables after references kept (`excluded_protected.csv`); 3.3 MB -> 10.4 MB.

## Not tested
Image-table cells against images; 1,377 cells without boxes; 93 auto tables cell by cell; header rows systematically; page order where it agrees with Poppler; ocr_text accuracy; captions on p293/p330; scanned p4-8; missing tables or links; the errata-append step; no clinical review.
