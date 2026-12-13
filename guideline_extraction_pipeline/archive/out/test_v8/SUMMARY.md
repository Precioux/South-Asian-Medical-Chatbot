# Test v8 (C1-C16 on chunks_v6_256.jsonl)

Independent tester (a sub-agent that built and changed nothing). It could not write this file (its Write tool refused report files): **this is its report transcribed by the builder**, shortened in wording only.
Tested file: `chunks_v6_as_tested.jsonl`. Scripts, logs, drawings and the rebuild are in this folder. Model-judged, no clinical review.

| # | test | checked | failed | result (as tested) |
|---|---|---|---|---|
| C1 | region coverage | 8,408 regions | 0 | PASS |
| C2 | words and cells | 96,366 words, 3,505 cells | 10 regions (9 known bullet glyphs, 1 new); 0 cells | FAIL |
| C3 | token limits | 1,208 | embed_text > 512: 0 (max 511); text > 384: 69 table chunks (37 > 512) | embed PASS; text over by design |
| C4, C5 | sections, fields | all | 0 | PASS |
| C6 | split table headers | 121 | 2 inherited | FAIL (minor) |
| C7 | image-only tables | 5 | 0 | PASS |
| C8 | figure chunks | 171 | 0 | PASS with remarks |
| C9 | boxes on page images | 30 | 0 box errors | PASS |
| C10, C11 | ids; reference lists | all | 0 | PASS |
| C12 | row groups | 85 boundaries | 22 cuts, all justified | PASS |
| C13 | caption lines | all | 0 | PASS |
| C14 | merged cells (own reconstruction) | 253 chunks, 5,413 positions, 1,732 merged | 0 | PASS (against the map) |
| C15 | "(continued)" | 14 tables, 41 chunks | 0 unjustified | PASS |
| C16 | figure titles | 23 new on page images; 37 pages of generic captions | new 0 wrong; 4 wrong inherited captions, 1 missed | FAIL for figure captions |
| extra | p115/p116 cell by cell; rebuild byte-identical | | 0 | PASS |

## Errors found
1. CRITICAL s26_snake_bites_0007 (p268): Russell's viper photo also captioned "Big eyed pit viper" (inherited from v5).
2. CRITICAL s26_snake_bites_0008 (p268): Malayan viper photo also captioned "Russell's viper" (inherited).
3. s14_cardiopulmonary_arrest_basic_0039 (p167): shows the neighbour's title and the next heading (inherited).
4. s34_acute_pulmonary_edema_0014 (p331): also shows the "Fig. 2" caption of the p330 figure (inherited).
5. NEW: s06_stroke_syndrome_emergency_0005: heading "B. Investigation" dropped.
Known/inherited: bullet glyphs (3444, 5885, 5365, 5375, 6025, 6029, 6451, 6453, 6461); table 3157 without header; s46_..._0043 footnote-only; 5 figure chunks without image (p165 panels hold clinical content);
empty Class/Level in the first block of tables 8423 / 8269 (merged value printed on the previous page); 3157 and 6043 without "(continued)"; "Ons et of actio" (p341). Missed caption: figure 1671.
Remarks: "(merged: same for N rows)" could mislead where fewer rows are in the part; id_map "unchanged" ignores image_path.
Not tested: clinical correctness; tests 1-14; merged cells against page images apart from p115/p116 (a wrong merge in the map would pass); image content; the OCR text.

## After the test (builder, NOT independently re-tested)
Fixed: 1, 2, 4, 5; 3 partly (the neighbour's title is gone, the heading "Pediatric defibrillation" stays); the row note now says "not all in this part". Re-ran the tester's c_all, c14, c13_c10_c11, c12, c6_c7 on the final file:
C1 0 missing; C2 9 known glyph regions, 0 cells; C14 0 problems; C13 0; C12 0 unjustified; C6 the 2 inherited; embed max 511; text > 384 still 69, largest now 689. C7 reports s17_initial_management_head_0008
because a caption word equals a cell text (same text as in v5: not a leak). C8, C9, C15, C16 were not re-run.
