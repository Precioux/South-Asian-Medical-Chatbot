# Test v12: what changed since test_v11 (41 chunks of chunks_v10, E39, README). Model verdicts, no clinical review.

Saved by the BUILDER from the text the independent tester returned. Tested file: `chunks_v10_as_tested.jsonl`. The delivered file was changed afterwards (last section); those changes were NOT tested by an agent.
Tester's scripts and logs are in this folder.

| Check | Verdict | Short reason |
|---|---|---|
| Changed list complete | PASS | exactly the 41 chunks of changed.tsv; 1,215 ids in the same order |
| A. Titles | FAIL (minor) | v11 wrong titles fixed; two p333 tables still have identical, non-specific titles |
| B. Meanings beside tables | PASS with remarks | v11 T2 items and p34 fixed; nothing attached to the wrong table |
| C. Text as printed | FAIL | added lines verbatim, but FDA short-form omissions change ratings B, D, X |
| D. Nothing else changed | FAIL (minor) | no content lost; missing `partial` flags, page rule inconsistent |
| E. README | FAIL (minor) | three statements not true in all cases |

## Errors
1. FDA Rating D dropped the "(eg, if the drug is needed in a life-threating situation ...)" condition (most serious).
2. Rating X dropped ", there is evidence of fetal risk based on human experience, or both".
3. Rating B dropped "(other than a decrease in fertility)". (All in `s50_cardiovascular_drugs_pregnancy_0006`-`_0014`, `_0016`, `_0017`; full text intact in `_0002`.)
4. `s35_hypertension_0001`, `_0002` (p333): both "HYPERTENSION / I. DEFINITION".
5. `s36_chronic_heart_failure_0019`, `_0020`: dose tables carry the recommendations slide title (documented limit).
6. No `partial` flag on title regions shown only in part: `s04_shock_0018` (1144), `s07_coma_0010` (1954), `s32_emergency_bradycardia_0002` (6343), `s33_pulmonary_embolism_0011` (6455).
7. Page rule: later note pages are added to `pdf_pages`, earlier ones (p251, p464) are not.
8. `s03_early_warning_score_0003`: whole repeated band table cut from `embed_text`; README names the flag only for mWHO. (`s49_..._0013` `embed_text` stops inside mWHO III.)
9. README: `pdf_pages` statement not true for `s27_massive_blood_transfusion_0003`, `s49_..._0013`, `s17_initial_management_head_0008`.
10. README: `title_added` claim not true for p159 table chunks and table 7803 (title region, no flag).
11. README: `partial` definition not honoured (item 6).

Remarks: p49-50 titles read "III. TIOLOGY" (as printed, no errata row); p278 abbreviation key not with its table; p43 band table without its printed heading; p34 row label "Dimensions: height × diameter (mm)" composed by the builder; continued parts on p467-468 do not name all columns (inherited).

Passed: mWHO lists verbatim and complete; E39 right; tokens <= 512; id map right; README counts right; MANIFEST 176/176; images exist.

Not checked: clinical correctness; unchanged chunks; full chunk tests; table values cell by cell; README claims about p47/p159/p379 typed titles, p165, p411/p421 fill, figure 1671, caption bullets, p4-8.
