# Independent test of out/map_filled_v1.jsonl (2026-12-08)

Report only: no project file was changed (sha256 and a size/mtime listing of out/ are the same before and after).
Independent engines: pypdfium2 5.15.2 and Poppler 26.12.0. All files named below are in out/test_v1/.

## Summary

| # | Test | Checked | Failed | Result |
|---|---|---|---|---|
| 1 | File and schema | 9,385 lines, 474 pages | 13 | FAIL (minor) |
| 2 | Completeness | 474 pages; 115,257 Poppler words vs 116,668 map words; also pdfium | 0 characters missing; 1 wrong glyph on p437; 16 words outside cells; glyph substitutions pp447-458; pp4-8 have no text | FAIL |
| 3 | Numbers with units / signs | 2,201 pairs; 558 < > signs on the render | 9 pairs split or separated; 4 printed >= stored as > | FAIL (critical) |
| 4 | Characters | 201,550 strings; 118 superscript spans | 0 private-use, 0 U+FFFD, 0 superscripts missed; newlines in 32 ocr_text; 3 non-NFC; 1 cell with false superscripts; stale words_inside | FAIL |
| 5 | Positions | 200 words, 200 cells, 50 figures; all boxes; also all 116,684 words and all boxed cells | sample: words 0, cells 2, figures 0; all: 1 word, 12 cells; 5 boxes off page; 5 cells outside table box; 30 overlapping cell pairs | FAIL |
| 6 | Order and continuity | 11,213 containers; 474 pages (all 56 differing viewed); 33 continuation links | 656 containers (622 list markers, 34 other); 12 pages wrong order; 5 false links; 2 more column mismatches; 0 section crossings | FAIL |
| 7 | Tables | 162 tables, 3,816 cells; 15 random auto tables (+93 others at sheet size) | 15-sample: 5 wrong content/structure (33%), 7 with any error (47%); 7 more serious errors outside the sample; 17 words in no cell; 1 broken grid; 1 of 25 references changed | FAIL (critical) |
| 8 | Figures | 166 figures; 95 real captions; 20 random by eye | 0 (notes only) | PASS |
| 9 | References and links | 1,293 links; 24 body mentions | 0 bad links; 4 mentions unresolved + 1 only to a text line; no refs entry for any Table mention; 1 false ref | FAIL |
| 10 | Sections | 51 sections, 461 footers, 13 starts viewed | 1 footer (p284, already in errata) | PASS |
| 11 | Excluded | 911 excluded regions; 2 hidden regions | 0 tables/clinical numbers excluded; 1 hidden text counted as content (p237) | FAIL (minor) |
| 12 | Errata | 29 rows; p414/p424 duplicate_of | 0 | PASS |
| 13 | Reproducibility | 2 builder runs, 15 hashes | 0 | PASS |
| 14 | Visual check | 10 pages | 4 pages show defects (p157, p296, p340, p355) | FAIL |

Seeds: positions 20261208 (words), 20261209 (cells), 20261210 (figures); 15 auto tables 20261209; 20 figures 20261210; section starts 20261211; visual pages 20261212 (p67, p97, p157, p164, p174).

## Most serious failures

1. Auto tables are labelled verified "auto" although many are wrong (test 7), including risk scores, drug-dose and prophylaxis tables.
2. p333 table 6651 (>=180, >=110, >=140) and p335 table 6710 (grade >=4) are stored with ">" (test 3).
3. p437 region 8657: an up-arrow on Y is decoded as a bullet, so the direction of change is lost (test 2).
4. Doses and thresholds separated from their numbers by word order (tests 3 and 6; e.g. p72, p86, p140, p253, p329, p452).
5. False continuation links join unrelated text or tables (test 6).

## Failures by test

### 1. Schema
13 picture regions on pp4-8 (ids 32-44, all excluded) have text = null (t01_failures.csv). Observation: parent_id / caption_of / continues_from keys are omitted rather than null on most regions; docling_ref is absent on 41 (as in the input). No input field of page_text_v6 changed. 8 new ids 9377-9384.

### 2. Completeness
Method: compared per page with both engines (characters, numbers, tokens). text_inside lines were counted only when no text region on that page holds them (0 such lines), so nothing is counted twice. Number differences on 9 pages (53,72,74,75,180,190,280,282,405) are ^ mark artefacts of the comparison; token differences are tokenisation artefacts.
- p437 region 8657: text "•Y, ↑X", print shows an up-arrow before both Y and X.
- pp447-456 (9 pages): the Wingdings2 pointing hand is written as Greek capital epsilon (about 29 times). p458 table 9138: checked box written as a bullet (meaning kept). Other Wingdings (arrow pp446-447, clock numerals p54 etc.) flattened to a bullet.
- words_outside_cells (reported separately): p297: 4 words (heart failure intervention surgery); p421: 12 words (- Recommendations for antibiotic treatment of infective endocarditis due to Staphylococcus spp).
- pp4-8 (scans) carry no text at all (excluded).

### 3. Numbers with units and signs
| page | pair in PDF | problem | map text |
|---|---|---|---|
| 72 | 75 × 10 9 | same container, not adjacent in its text | 10^9/L o Consider transfusion of platelets when the platelet count is < 75 × bas |
| 86 | ≤ 8 | same container, not adjacent in its text | Priority on arrival is making sure that airway (A), breathing (B), and circulati |
| 140 | 2 mg | same container, not adjacent in its text | 1–2 • Administer test dose mg IV/IM: |
| 253 | ≤ 180 | same container, not adjacent in its text | • (≤ Glucose control 180 mg/dL) |
| 296 | ≤ 108 | SPLIT | Low ≤ |
| 296 | > 3 | SPLIT | > |
| 309 | 0.75 mg | same container, not adjacent in its text | Lidocaine IV: 1 mg/kg bolus, 1–3mg/min or 1-1.5 mg/kg. Repeat 0.5–0.75 ■ mg/kg b |
| 452 | > 27 | same container, not adjacent in its text | - Intervention before pregnancy is recommended if ascending aorta ≥ 45mm in pati |
| 452 | ≥ 50 | same container, not adjacent in its text | - Intervention before pregnancy is recommended if ascending aorta ≥ 45mm in pati |

Comparators:
| page | table | map word | print |
|---|---|---|---|
| 333 | 6651 | >180 | printed with an underline, i.e. >= |
| 333 | 6651 | >110 | printed with an underline, i.e. >= |
| 333 | 6651 | >140 | printed with an underline, i.e. >= |
| 335 | 6710 | >4, | printed with an underline, i.e. >= |


### 4. Characters
- Control characters: only line feeds, in 32 ocr_text strings (text_inside also uses newlines).
- Not NFC: p301 region 6150 (3 strings: Medecine, College with accents); excluded.csv is not NFC either.
- p435 table 8630: false superscripts "^25 ^to ^50 ^mg ^orally".
- Table words_inside keeps old unmarked text (p282 table 5717: ">50x109", ">150x109/L").
- ocr_text (search only): p217 region 4312 contains model control tokens such as <|box_end|>; 23 figures have repetition loops.
- 10^9 on p72, p74, p75, p280 is correct.
Full list: t04_bad_chars.csv, t04_superscripts.csv.

### 5. Positions
- Sample cell failures: p287 table 5837 r3c2 (empty, box holds "4 5") and r0c1 (box holds "Add toScore").
- Only word mismatch in the document: p437 region 8657.
| page | table | row | col | stored | read in box |
|---|---|---|---|---|---|
| 273 | 5501 | 0 | 2 |  | Antivenoms  |
| 287 | 5837 | 0 | 1 | Add to | Add toScore  |
| 287 | 5837 | 2 | 3 | 0.8 1.6 2.2 4.4 16.1 23.4 | 0.8 1.6 2.2 4.4 7.3 12.4 16.1 23.4  |
| 287 | 5837 | 3 | 2 |  | 4 5  |
| 287 | 5837 | 3 | 4 |  | 1.2 2.2  |
| 296 | 6032 | 1 | 1 |  | ≤ 108 < 1  |
| 296 | 6032 | 3 | 1 | >140 3 | >140 > 3  |
| 296 | 6032 | 4 | 1 | 6 GRACE risk score | GRACE risk score Post-discharge to 6 |
| 297 | 6043 | 1 | 2 | Should be considered when no signs of ac | Should be considered when no signs of ac |
| 297 | 6049 | 7 | 0 | o High-risk criteria • | o Recurrent High-risk criteria • Rise of |
| 297 | 6049 | 10 | 0 | • Grace score > 140 Intermediate-risk cr | • Grace score > 140 Intermediate-risk cr |
| 341 | 6871 | 1 | 1 | 1-2 min | n 1-2  min  |

(p341 'n' is a clipped glyph that is not printed; intended.)
- 1,377 cells in 34 tables have no box: NOT position-checked.
- Figures: sizes within 3 px; mean pixel difference median 2.18, max 11.21 (p166 r3254, looked at: same content, rendering difference).
- Boxes outside the page: pp4-8 pdf_image regions 32, 35, 38, 40, 42 (842x595 frame on a 595x842 rotated page).
- Cells outside grid_box: p266 5363. Outside l/t/r/b: p56 1215, p266 5363, p296 6041 (grid_box deliberately larger).
- 30 overlapping cell pairs in tables 5363, 5501, 5837, 6032, 6043, 6049, 9138 (21 overlap by more than 3 pt both ways). Details: t05_geometry.csv.

### 6. Order and continuity
Order inside regions/cells (656 of 11,213 differ from print): 622 are only a list marker or number moved (e.g. p16). The other 34 (some are benign layout, e.g. dot leaders on p9):
| page | region | cell | class | map order |
|---|---|---|---|---|
| 9 | 46 |  | other words moved | Decision Letter i ........................................................................ |
| 17 | 377 |  | other words moved | A Patients who present to the Emergency Room (ER) are typically unselected on arrival. cri |
| 33 | 863 |  | other words moved | Many hospitals use oxygen cylinders, the pressure is in Bar. A full compressed cylinder is |
| 72 | 1561 |  | other words moved, a number involved | 10^9/L o Consider transfusion of platelets when the platelet count is < 75 × based on labo |
| 86 | 1824 |  | other words moved, comparator in region | Priority on arrival is making sure that airway (A), breathing (B), and circulation (C) are |
| 103 | 2107 |  | other words moved | reserves) • Elderly (Decrease physiologic |
| 140 | 2777 |  | other words moved, a number involved | 1–2 • Administer test dose mg IV/IM: |
| 145 | 2858 |  | other words moved | Prof. CHHUOY Meng, Dr. TES Sovannara, Dr. KROUCH Sophallyda, Prof. CHHOR Nareth, HUN Vanas |
| 176 | 3489 |  | other words moved | K^+ o If the initial is low (3–4 mEq/L), give 40 mEq in first L |
| 176 | 3490 |  | other words moved, comparator in region | K^+ K^+ o If serum is <3 mEq/L hold insulin and give 10–20 mEq/hr until >3.3, then add 40  |
| 243 | 4874 |  | other words moved, a number involved | • (≤48h) Rapid installation hyponatremia |
| 244 | 4895 |  | other words moved | Na^+ K^+- Na^+) = [(infusate + infusate serum / (TBW + 1)] TBW |
| 244 | 4901 |  | other words moved | Na^+ o Done as a continuous infusion of 3% to increase the serum 6 to 8 mEq/L, with the go |
| 245 | 4916 |  | other words moved, comparator in region | • Rapid correction of severe symptomatic hyponatremia has been associated with central pon |
| 245 | 4917 |  | other words moved | • Na^+ Caution: If severe, consider hypertonic saline (3% chloride) with central Na^+ line |
| 253 | 5072 |  | other words moved, comparator in region | • (≤ Glucose control 180 mg/dL) |
| 253 | 5080 |  | other words moved | vancomycin (loading dose 25 mg/kg) + gram-negative coverage (3rd- o β-lactam/β-lactamase g |
| 303 | 6176 |  | other words moved, a number involved | Step 4 The clinical likelihood of obstructive CAD is estimated. A new phrase has been coin |
| 316 | 6372 |  | other words moved | intervention^# B. Non-pharmacological |
| 318 | 6389 |  | other words moved | Case #2: A 53-year-old female with history of diabetes, hypertension and chronic kidney di |
| 329 | 6574 |  | other words moved, a number involved | - → ≥95% O2 10 L/min SpO2 |
| 329 | 6580 |  | other words moved, a number involved | • 3-5μg/kg/min Inotrope drug: Dobutamine= |
| 329 | 6581 |  | other words moved, a number involved | • 0.2-0.5μg/kg/min Vasopressor: Norepinephrine= |
| 329 | 6606 |  | other words moved, a number involved | • 3μg/kg/min Low-dose dopamine= |
| 334 | 6678 |  | other words moved, comparator in region | NO OBPM ≥ 140/90 mm Hg |
| 336 | 6755 |  | other words moved | C^a,b A + |
| 336 | 6780 |  | other words moved, comparator in region | d) Caution with spironolactone or other potassium sparing diuretics when estimated GFR<45  |
| 340 | 6829 |  | other words moved | diseases HELLP syndrome, disease, acute heart failure |
| 367 | 7385 |  | other words moved, a number involved | 2^nd . Systolic murmur: Maximal at left sternum, space of intercostal (ribs), radiation to |
| 389 | 7871 |  | other words moved, a number involved | <1.5cm^2 3. Sever MS, MSA |
| 433 | 8592 |  | other words moved | - In early stage: symptoms secondary to a reduction in cardiac output fatigue and exertion |
| 452 | 9014 |  | other words moved, a number involved | - Intervention before pregnancy is recommended if ascending aorta ≥ 45mm in patients with  |
| 454 | 9051 |  | other words moved, a number involved | - Regardless of symptoms, pre-pregnancy surgery should be considered in (27.5mm/m^2). pati |
| 472 | 9329 |  | other words moved | severe^† o In patients with PH undergoing elevated-risk NCS, Referral to or consultation w |

Page order: 56 pages differ from Poppler, all viewed as thumbnails: 3, 11, 12, 13, 18, 24, 25, 26, 64, 67, 79, 90, 103, 107, 137, 146, 150, 158, 167, 171, 173, 176, 177, 179, 199, 207, 221, 234, 256, 274, 283, 294, 299, 305, 334, 336, 339, 340, 343, 346, 347, 348, 353, 355, 364, 366, 377, 383, 384, 408, 409, 418, 428, 437, 438, 439. Real problems (the others are Poppler blocking artefacts or acceptable):
| page | problem |
|---|---|
| 12 | one merged region "Hemoglobin Hemoglobin A1c" breaks abbreviation/meaning pairs |
| 167 | ruled table not detected; row labels CPR/Defibrillate fall mid-content |
| 299 | flowchart: multi-line boxes interleaved row by row |
| 334 | flowchart: multi-line boxes interleaved row by row |
| 336 | flowchart: multi-line boxes interleaved row by row |
| 340 | table 9377 (order parent+0.5) comes before 17 flowchart texts although it is at the page bottom |
| 353 | table 9378 comes before the title above it |
| 408 | flowchart: multi-line boxes interleaved row by row |
| 418 | flowchart: multi-line boxes interleaved row by row |
| 437 | flowchart: multi-line boxes interleaved row by row |
| 438 | flowchart: multi-line boxes interleaved row by row |
| 439 | flowchart: multi-line boxes interleaved row by row |

Continuations:
| from | to | link | problem |
|---|---|---|---|
| 85 | 86 | 1822 -> 1824 | false link |
| 190 | 191 | 3785 -> 3788 | false link (heading to body) |
| 456 | 457 | 9103 -> 9107 | false link |
| 80 | 81 | table 1716 -> 1730 | false link (WFNS scale to ICH score), columns differ |
| 157 | 158 | table 3157 -> 3164 | false link (a new ACLS table) |
| 296 | 297 | table 6041 -> 6043 | column count 2 vs 3 |
| 460 | 461 | table, 3 vs 2 columns | column count differs; the print has an empty third column |

Missing links noticed (not required): p49->50 (1070->1072), p56->57 (1220->1222).

### 7. Tables
- Words inside a table box but in no cell: 17 (p266 1, p297 table 6049 4, p421 table 8423 12).
- p335 table 6710: overlapping spans / unequal columns. No gaps. All 14 header_from targets are real header rows. tables_v2 vs map: 0 differences.
- References: 24 of 25 identical to out/tables_3a; p296 6041 differs (oxygen row added in step 3c) but is still labelled "reference".
- All image-table cells are verified false; 5 image reference tables have table-level verified "reference".
- 15 sampled auto tables: 273/5501, 460/9193, 426/8449, 296/6032, 315/6344, 342/6873, 435/8630, 269/5392, 406/8144, 404/8107, 290/5908, 417/8322, 464/9261, 49/1070, 207/4073.
| page | table | found in | severity | problem |
|---|---|---|---|---|
| 296 | 6032 | sample | critical | GRACE risk table scrambled: sign and number in different cells |
| 435 | 8630 | sample | critical | Indomethacin dose written as false superscripts "^25 ^to ^50 ^mg ^orally"; last colchicine row split |
| 406 | 8144 | sample | critical | merged Orthopedics cell split; changes which rows LMWH/Rivaroxaban belong to |
| 269 | 5392 | sample | structure | bullets split into own column; category-row spans lost |
| 273 | 5501 | sample | structure | 4 columns, print has 3 |
| 49 | 1070 | sample | header | header_rows 0, a header is printed |
| 290 | 5908 | sample | header | header_rows 2, should be 1 |
| 297 | 6049 | extra | critical | high/intermediate/low risk criteria merged into one cell; "Invasive (<72H)" and "Noninvasive test" merged; 4 words in no cell |
| 297 | 6043 | extra | critical | "If no contre-indication" (ACE/ARB) moved into the Betablocker cell; rows 10-11 broken |
| 287 | 5837 | extra | critical | TIMI STEMI score completely scrambled |
| 461 | 9197 | extra | critical | VTE prophylaxis Table 8: criteria and management interleaved across rows/cells; columns merged |
| 157 | 3157 | extra | critical | "Mouth to stoma" moved from the Circulation row to the Defibrillation row |
| 296 | 6030 | extra | critical | two independent side-by-side tables merged; rows pair unrelated values |
| 466 | 9275 | extra | critical | "sildenafil)" merged into the "Diuretics" section row; footer row merged |
| 465 | 9273 | extra | header | header_rows = 4 |

The 93 auto tables outside the sample were viewed at contact-sheet resolution only, so the "extra" list is a lower bound. Many other header_rows = 0 on printed headers were not counted. p90 ("Table 1_ Etiology...") and p167 print ruled tables that are not table regions.

### 8. Figures
All 166 have readable image files. 60 real captions are in the page text layer, 33 are printed in the image; p385 captions of 7797/7798 are printed on the page but outside their own crop (text has a stray "(Ao )"). p293 5983 and p330 6610 take captions from the next page (those two pages were not looked at). No evidence that OCR text reached an answer field (provenance cannot be proven). duplicate_of correct. Debatable: p157 3160 box includes the next heading.

### 9. References and links
0 bad targets in 1,293 links; refs and referenced_by agree. Of 24 body mentions:
- p116 2307 "Table 6": no Table 6 in the section (looks like a source-document error).
- p296 table 6041 "Table 3" and "Table 4": the targets are image tables 6051/6052 (p298), which have no caption_text.
- p436 8636 "table 2": no table 2 in the section (source-document error).
- p315 6343 "Table 1": its caption line 6345 is not linked to table 6344.
- The map records refs only for figure/algorithm/graphic: 13 of the 24 mentions (all Table mentions and p309 "Algorithm 3-") have no refs entry.
- p203 4011: a false ref "fig1" taken from a URL (status unresolved).
Full list: t09_mentions.csv. "Caption itself" occurrences were not counted as mentions.

### 10. Sections
The table of contents was parsed independently (51 entries, all agree with sections.json). Each section starts at its heading, first on its page, on printed page + 13. Starts viewed: 89, 108, 120, 206, 266, 276, 285, 293, 306, 384, 392, 417, 432. p284 footer prints 288 (expected 271; in errata). 286 non-excluded regions on pp11-15 have a section title (Abbreviation, Introduction) but no section number (front matter, outside the 51).

### 11. Excluded
No table is excluded. The 26 excluded pictures / unit-like hits are 22 pictures of class "other" on pp1-8 and 4 citation lines. excluded.csv matches the map (911). excluded_protected.csv: 3 tables, correctly not excluded.
- p237 region 4730 "VIII." is hidden_under_picture (painted under the image) but is not excluded and is also the text_inside of picture 4731. p16 region 373 is correctly excluded.

### 12. Errata
All 29 rows point to existing pages/regions; the 28 older rows are unchanged from the .before copy; printed text is kept. p194 "GCS = 9-163" exists only in the image (confirmed). p355: confirmed on Poppler and pdfium renders. p414/p424: duplicate_of set both for pictures and tables; 58 cells identical and equal to the images viewed.
Not failures, but not in the p355 row: the truncated label "Multi-professional d", "CRT-P/0", "defidency". Drug labels on p355 (ACE-I/ARNI, BB, MRA, SGLT2i, Diu(retics), Digoxin, CABG, Hydralazine/ISDN, ARB) are raster only, so the map has no text for them (ocr_text is empty), and region 7137 reads "S R with LBBB / 50 ms" with no damage flag on the region itself (only on picture 7132). Also seen: p194 "Severe heeead injury", p437 "Invection (TB)".

### 13. Reproducibility
Two runs (repro/, repro2/): map_filled_v1.jsonl, excluded.csv, excluded_protected.csv and report.json byte-identical to the delivered files. The errata-append step runs only for outdir "out" and was not exercised.

sha256 of inputs, outputs and builder (unchanged after testing):
```
cd931a7367e6bbc7058ceff813fc4c84a5c31a61be8acbd6abf8b9127026e0e3  out/map_filled_v1.jsonl
e661248ea71c75e12b59fd7fb4f2306824e7cc8dae1cc819b80ad58c45ab035c  out/excluded.csv
4198bd2f8453e47f3024f52caf92a8088bd86c92eeee120340d0e7b7f065ff02  out/excluded_protected.csv
a673e273420de6120947a9a57ea9b9095b58d869801965eb14ddfceb6393e023  out/guideline_errata.csv
73eecff38fa4bd35cedc6d026c12815b9b2bc1dc7944c3df2f51609e65d34ad8  out/page_text_v6.jsonl
6d77413d7cede1053e8410cf2e4bc44761b734de8d77c48a7c34da68daab1780  out/tables_v2.jsonl
6a16e79aa208e4843437cae0eaebd1d6ab845b68940e846b18b3c943acfc448c  out/figures_v1.jsonl
eb77a9a424a3ea9ef9567b1b1a9e43d6c08eb8d8558d476c6af1a4d2f969c6bb  out/map_filled_work/guideline_errata.before.csv
432b63252bbc8f7f9f7f53adf04c23a5c655e54da5d3ce09faadb22b39844fa7  out/map_filled_work/build.py
9258a76fad1ead7698515a0134248e2f531134e9230d53324b3539851c87a715  out/map_filled_work/report.json
5c3020d91947f52e0404d70022500b896583e72bde764a5fdbeae19535d4c679  ../out/pipeline/stage4_chunk/sections.json
b2f27ee9315fac3ab5d705126f46a948e33d061b2b731e7a50dd54db406a2610  ../data/source.pdf
30b9854b239b4156560ce8ff1733e93a64004e4d29177ce6fdc04a1698f4f02d  fix_text.py
cad93fcf13200f819d38dba987e65aa16799da0284cd45b96e3a5f6d8e352842  out/tables_3a/common.py
deea647c92682d097377a4ab61cda33548d16f2b5847e389248d7416e22ee81e  out/page_text_v5.jsonl
```

### 14. Visual check (figs/t14_*.png)
p115, p116, p67, p97, p164, p174: no problem seen. p157: "Mouth to stoma" in the wrong row; picture box includes a heading. p296: table 6030 merges two tables, 6032 scrambled, "SpO2 < 90%" ordered before "1. Oxygen:". p340: table 9377 ordered before the flowchart texts. p355: damaged in the PDF; raster labels have no text.

## What was NOT tested
- Cell content of image tables against their images (only the errata items and the p414/p424 tables were looked at).
- Position of the 1,377 cells without boxes.
- The 93 non-sampled auto tables cell by cell (sheet resolution only); header_rows errors not systematically counted.
- Page order of the 418 pages that agree with Poppler; flowchart internal order judged from thumbnails only.
- Accuracy of ocr_text; the next-page captions of p293/p330.
- Text of the scanned pages 4-8; content of the excluded front-page pictures.
- Whether tables or continuation links are missing (only those noticed are listed).
- No clinical review and no systematic search for further source-document errors.
