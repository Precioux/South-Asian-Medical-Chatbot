# Test v11 of chunks_v9_256.jsonl (model-judged, no clinical review)

Saved by the BUILDER from the text the independent tester returned (the Write tool refused the tester's own file; it did not work around it). The tester's scripts, logs, figures and rebuild are in this folder.
Tested file: `chunks_v9_as_tested.jsonl`. The delivered `chunks_v9_256.jsonl` was changed afterwards (last section, builder-checked only).

## Pass/fail
| test | result | short reason |
|---|---|---|
| C1 regions in chunks | PASS (remark) | 2 of 8,408 in no chunk: decorative arrows 8583, 8585 (p433) |
| C2 words and cells | FAIL (inherited) | 7 bullet glyphs missing; 0 of 3,505 cells missing |
| C3 token limits | FAIL against the 384 rule | 75 table chunks over 384, max 742 (v8: 70, 689); embed_text <= 512 passes |
| C4 section / one table | PASS (by design) | 11 chunks list two tables |
| C5 required fields | PASS | |
| C6 split tables repeat caption and header | FAIL (inherited) | table 3157; s46_infectious_endocarditis_0043 |
| C7 image-only tables | PASS | |
| C8 figure text clean | PASS (remark) | figure chunks identical to v8 |
| C9 30 random chunks on the page | PASS (remarks) | no content error seen |
| C10 id map | PASS | |
| C11 no reference items | PASS | |
| C12 empty chunks, row-group cuts | PASS (remark) | 22 in-group cuts, all unavoidable; s04_shock_0025 holds only the "Notes" row |
| C13 marker glyphs in titles | PASS (remark) | no bullet or "o"; several titles keep a leading dash |
| T1 title of every table | FAIL | 2 wrong, several misleading or vague |
| T2 score meaning in the same chunk | FAIL | NEWS-2 meanings still separate; one note on a table it does not describe |
| T3 table 9275 | PASS | |
| T4 ids, order, nothing else changed | PASS (remark) | |
| T5 handoff | FAIL (README only) | files, images and MANIFEST right |
| T6 rebuild | PASS | byte-identical |

## T1: titles (all 173 tables looked at on page images)
Wrong:
- 1959 (p93, s07_coma_0010): "VI. DIFFERENTIAL DIAGNOSIS (continued)" is not a continuation, and does not say coma versus delirium/dementia.
- 6459 (p323, s33_pulmonary_embolism_0011): "3. Anticoagulation therapy (continued)"; the nearest title is the VKA line at the bottom of p322 and this is a new table.

Misleading:
- 7127 (p353, s36_chronic_heart_failure_0019), 7129 (p354, _0020): "+ New Guideline HF treatment with LV dysfunction:" introduces the Stage 1-4 list on p351; does not say these are starting and target doses.
- 6344 (p315, s32_emergency_bradycardia_0002): title is the sentence printed below the table ("The above causes ...").
- 1147 (p54, s04_shock_0018): "(SOFA) (continued)" on a separate mortality table.

Too vague: 8144, 8150 (p406) both "2. Surgical patients"; 9381 (p304) "7. Algorithm:"; 6650, 6651 (p333) both "I. DEFINITION"; 1068, 1070, 1072, 1074 (p49-50) shock type only.
Vague but the header row makes up for it: 1220, 1222, 1231, 1989, 1991, 5283, 6034, 6462, 8167, 8168, 8322, 8323, 8297, 8449, 8517.
All other titles and "(continued)" marks judged right. Typed titles match the print.

## T2: score and classification tables
Right: added lines of 965, 974, 1730, 3797, 5041, 5283, 5392, 6034, 7940, 8117; band pairs 1145+1147, 5837+9385, 6026+6027, 6030+9386, 6496+9391, 6499+9392, 8084+9393+9394, 8104+8107, 8110+8112.

Still separated:
- NEWS-2 p43: table 965 (s03_early_warning_score_0003, _0004) lacks the aggregate score / risk / response table 971 (_0006).
- NEWS-2 p252: table 5039 lacks "Score NEWS-2 >= 5 indicate possible severe sepsis" (p251, only in s24_sepsis_septic_shock_0007).
- FDA category letters in tables 9273/9275/9277 (p465-467): definitions only in table 9261 (p464).
- p278 footnote "* 450 mL blood and 63 mL citrate-phosphate-dextrose ..." belongs to the blood products table (5598/5600), only in text chunks.
- p304 abbreviation key (BB, DHP-CCB, LAN) only in s30_chronic_coronary_syndrome_0008, not with table 9381.

Wrong attachment (p34, s02_oxygen_therapy_respiratory_0016, table 866): the "Note: dimensions" and Source lines describe the cylinder drawing's numbers, which this table lacks; the table also has an empty header row (cylinder letters D, E, F, G, J missing).

## T5: README wrong or incomplete
1. "(continued) for a continuation": not so for 6459, 1959.
2. "Interpretation lines are repeated": not complete (NEWS-2 p43, p252).
3. Titles typed from pictures omit "Table 4" on p298.
4. Not listed as limits: table 3157 continued without header; missing cylinder letters.
5. p353/p354 "last heading before them": true only of text-layer headings.
Right: 177 files, 176 MANIFEST rows with correct sizes and sha256, 182 chunks with image, 173 distinct images; 1,215 chunks (779/259/177), 38 errata rows, 75 over 384 (max 742), 54 generic captions, 8 split pictures.

## Passing details
T3: parts 1 of 2 and 2 of 2; joined search_text identical to v8; with special tokens 503 and 151; file max 512.
T4: 1,215 ids in order; 1,136 unchanged, 79 modified (all table chunks); every v8 text contained in v9. Remark: 26 table chunks gained earlier pdf_pages from the title region; the README explains multiple pages only for figures.
T6: byte-identical chunks, id map and titles_notes.md.
C2 missing bullets: regions 3444, 5365, 5375, 5885, 6451, 6453, 6461. C4 two-table chunks: s04_shock_0016, _0017; s17_..._0008; s28_..._0008; s29_..._0011, _0013; s33_..._0015, _0017; s43_..._0013; s44_..._0002, _0004.
C9 inherited remarks: endocarditis footnote ends "should be" with no value; s41_mitral_stenosis_ms_0006 shows only the first caption sentence. C13: leading dash on 13 titles.

## Not checked
Clinical correctness; map tests 1-14; p4-8; eye judgements on ~800 px images; table cells not re-checked; T2 not exhaustive, score content in running text and figures not checked; C9 read long chunks partly; split search texts compared with v8 only.
