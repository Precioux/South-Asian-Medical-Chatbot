# Test v9 (chunks v7): transcription by the builder of an independent sub-agent's report (it could not write report files). Model-judged, no clinical review.

PASS: C1, C3 (embed max 511; text > 384 in 69 table chunks, max 689, by design), C4, C5, C7, C8 (remark), C9, C10, C11, C12, C13, N3 (remarks), N4, N5, N7.
FAIL: C2 (9 known bullet-glyph regions: 3444 5365 5375 5885 6025 6029 6451 6453 6461); C6 (inherited: table 3157, s46_infectious_endocarditis_0043);
N1 (s48_constrictive_pericarditis_0002/_0004 give a reader nothing, flagged); N2 (printed items in no chunk on p34, 43, 47, 159, 252 (title and SpO2 scale-2 footnote), 298: same list as the builder's);
N6 (README only: ids, manifest and images right).

## Errors found
1. p419 s46_..._0007/_0008: two criteria lines garbled (damaged in the PDF itself); no errata id or flag. p409 has an intact copy. -> README limit added after the test; chunks unchanged.
2. README: "56 generic captions", file has 54. -> corrected.
3. README: two-page figure title "on the page before": false for s29_..._0003 and s34_..._0013 (after). -> corrected.
4. README understated the p165 search cut: 64/325 OCR words (_0033), 266/513 (_0034). -> corrected.
5. s46_..._0011, _0012, _0041 (p420, table 8420) have no title line (inherited, not fixed).

Remarks: p165 OCR "CO," for CO2, "B-Blocker" for β-Blocker, reference marks garbled; no wrong dose or drug name seen. s45_..._0014 / s46_..._0013 do not say their paediatric doses belong to the 2-week regimen,
cite only p411/p421 (I and B are printed on p410/p420), and their embed_text still has empty Class/Level; map and tables still have the empty cells. Thin chunks: s46_..._0043, s04_shock_0025.
The README corrections were made after the test and were not re-tested.

Not tested: clinical correctness; map tests 1-14; p4-8; table cells against page images (only skimmed; cell check is against the map); figure crops beyond the C9 sample; OCR search text other than p165.
Scripts, logs, figures, rebuild: scripts/ logs/ figs/ repro/.
