# C12 audit: cuts inside row groups

61 cuts inside a group, 0 not justified (group + header <= 384), 0 justified without the label repeated, 0 label/header-only chunks

| table | page | kind | group rows | group tokens | justified | label repeated | cut after row | chunks |
|---|---|---|---|---|---|---|---|---|
| 8269 | 411 | label | [11, 23] | 471 | True | True | 17 | s45_infectious_endocarditis_0016, s45_infectious_endocarditis_0017 |
| 8269 | 411 | label | [24, 36] | 431 | True | True | 29 | s45_infectious_endocarditis_0044, s45_infectious_endocarditis_0045 |
| 8274 | 412 | label | [0, 18] | 685 | True | True | 7 | s45_infectious_endocarditis_0019, s45_infectious_endocarditis_0020 |
| 8274 | 412 | span | [8, 18] | 412 | True | None | 15 | s45_infectious_endocarditis_0020, s45_infectious_endocarditis_0021 |
| 8274 | 412 | label | [0, 18] | 685 | True | True | 15 | s45_infectious_endocarditis_0020, s45_infectious_endocarditis_0021 |
| 8274 | 412 | label | [19, 43] | 949 | True | True | 24 | s45_infectious_endocarditis_0022, s45_infectious_endocarditis_0023 |
| 8274 | 412 | span | [25, 33] | 327 | True | None | 32 | s45_infectious_endocarditis_0023, s45_infectious_endocarditis_0024 |
| 8274 | 412 | label | [19, 43] | 949 | True | True | 32 | s45_infectious_endocarditis_0023, s45_infectious_endocarditis_0024 |
| 8274 | 412 | label | [19, 43] | 949 | True | True | 37 | s45_infectious_endocarditis_0024, s45_infectious_endocarditis_0046 |
| 8276 | 413 | label | [0, 18] | 717 | True | True | 5 | s45_infectious_endocarditis_0025, s45_infectious_endocarditis_0026 |
| 8276 | 413 | span | [6, 14] | 332 | True | None | 13 | s45_infectious_endocarditis_0026, s45_infectious_endocarditis_0027 |
| 8276 | 413 | label | [0, 18] | 717 | True | True | 13 | s45_infectious_endocarditis_0026, s45_infectious_endocarditis_0027 |
| 8280 | 413 | span | [1, 10] | 341 | True | None | 9 | s45_infectious_endocarditis_0029, s45_infectious_endocarditis_0030 |
| 8280 | 413 | label | [0, 21] | 755 | True | True | 9 | s45_infectious_endocarditis_0029, s45_infectious_endocarditis_0030 |
| 8280 | 413 | label | [0, 21] | 755 | True | True | 10 | s45_infectious_endocarditis_0030, s45_infectious_endocarditis_0031 |
| 8280 | 413 | span | [11, 21] | 390 | True | None | 18 | s45_infectious_endocarditis_0031, s45_infectious_endocarditis_0047 |
| 8280 | 413 | label | [0, 21] | 755 | True | True | 18 | s45_infectious_endocarditis_0031, s45_infectious_endocarditis_0047 |
| 8420 | 420 | span | [2, 10] | 316 | True | None | 9 | s46_infectious_endocarditis_0011, s46_infectious_endocarditis_0012 |
| 8420 | 420 | label | [1, 10] | 344 | True | True | 9 | s46_infectious_endocarditis_0011, s46_infectious_endocarditis_0012 |
| 8423 | 421 | label | [11, 23] | 471 | True | True | 17 | s46_infectious_endocarditis_0015, s46_infectious_endocarditis_0016 |
| 8423 | 421 | label | [24, 36] | 431 | True | True | 29 | s46_infectious_endocarditis_0017, s46_infectious_endocarditis_0042 |
| 8427 | 422 | label | [0, 18] | 685 | True | True | 7 | s46_infectious_endocarditis_0018, s46_infectious_endocarditis_0019 |
| 8427 | 422 | span | [8, 18] | 412 | True | None | 15 | s46_infectious_endocarditis_0019, s46_infectious_endocarditis_0020 |
| 8427 | 422 | label | [0, 18] | 685 | True | True | 15 | s46_infectious_endocarditis_0019, s46_infectious_endocarditis_0020 |
| 8427 | 422 | label | [19, 43] | 949 | True | True | 24 | s46_infectious_endocarditis_0021, s46_infectious_endocarditis_0022 |
| 8427 | 422 | span | [25, 33] | 327 | True | None | 32 | s46_infectious_endocarditis_0022, s46_infectious_endocarditis_0023 |
| 8427 | 422 | label | [19, 43] | 949 | True | True | 32 | s46_infectious_endocarditis_0022, s46_infectious_endocarditis_0023 |
| 8427 | 422 | label | [19, 43] | 949 | True | True | 37 | s46_infectious_endocarditis_0023, s46_infectious_endocarditis_0044 |
| 8429 | 423 | label | [0, 18] | 717 | True | True | 5 | s46_infectious_endocarditis_0024, s46_infectious_endocarditis_0025 |
| 8429 | 423 | span | [6, 14] | 332 | True | None | 13 | s46_infectious_endocarditis_0025, s46_infectious_endocarditis_0026 |
| 8429 | 423 | label | [0, 18] | 717 | True | True | 13 | s46_infectious_endocarditis_0025, s46_infectious_endocarditis_0026 |
| 8432 | 423 | span | [1, 10] | 341 | True | None | 9 | s46_infectious_endocarditis_0028, s46_infectious_endocarditis_0029 |
| 8432 | 423 | label | [0, 21] | 755 | True | True | 9 | s46_infectious_endocarditis_0028, s46_infectious_endocarditis_0029 |
| 8432 | 423 | label | [0, 21] | 755 | True | True | 10 | s46_infectious_endocarditis_0029, s46_infectious_endocarditis_0030 |
| 8432 | 423 | span | [11, 21] | 390 | True | None | 18 | s46_infectious_endocarditis_0030, s46_infectious_endocarditis_0045 |
| 8432 | 423 | label | [0, 21] | 755 | True | True | 18 | s46_infectious_endocarditis_0030, s46_infectious_endocarditis_0045 |
| 9273 | 465 | span | [1, 4] | 394 | True | None | 2 | s50_cardiovascular_drugs_pregnancy_0006, s50_cardiovascular_drugs_pregnancy_0007 |
| 9273 | 465 | label | [0, 6] | 493 | True | True | 2 | s50_cardiovascular_drugs_pregnancy_0006, s50_cardiovascular_drugs_pregnancy_0007 |
| 9273 | 465 | label | [0, 6] | 493 | True | True | 4 | s50_cardiovascular_drugs_pregnancy_0007, s50_cardiovascular_drugs_pregnancy_0016 |
| 9277 | 467 | label | [0, 7] | 497 | True | True | 1 | s50_cardiovascular_drugs_pregnancy_0009, s50_cardiovascular_drugs_pregnancy_0010 |
| 9277 | 467 | label | [0, 7] | 497 | True | True | 5 | s50_cardiovascular_drugs_pregnancy_0010, s50_cardiovascular_drugs_pregnancy_0011 |
| 9277 | 467 | span | [12, 15] | 386 | True | None | 14 | s50_cardiovascular_drugs_pregnancy_0012, s50_cardiovascular_drugs_pregnancy_0013 |
| 9277 | 467 | label | [11, 19] | 537 | True | True | 14 | s50_cardiovascular_drugs_pregnancy_0012, s50_cardiovascular_drugs_pregnancy_0013 |
| 9382 | 410 | span | [2, 10] | 316 | True | None | 6 | s45_infectious_endocarditis_0011, s45_infectious_endocarditis_0012 |
| 9382 | 410 | label | [1, 10] | 344 | True | True | 6 | s45_infectious_endocarditis_0011, s45_infectious_endocarditis_0012 |
| 9383 | 414 | span | [1, 9] | 303 | True | None | 5 | s45_infectious_endocarditis_0032, s45_infectious_endocarditis_0033 |
| 9383 | 414 | label | [0, 9] | 324 | True | True | 5 | s45_infectious_endocarditis_0032, s45_infectious_endocarditis_0033 |
| 9383 | 414 | span | [11, 17] | 239 | True | None | 14 | s45_infectious_endocarditis_0034, s45_infectious_endocarditis_0035 |
| 9383 | 414 | label | [10, 17] | 271 | True | True | 14 | s45_infectious_endocarditis_0034, s45_infectious_endocarditis_0035 |
| 9383 | 414 | span | [19, 31] | 461 | True | None | 22 | s45_infectious_endocarditis_0036, s45_infectious_endocarditis_0037 |
| 9383 | 414 | label | [18, 31] | 488 | True | True | 22 | s45_infectious_endocarditis_0036, s45_infectious_endocarditis_0037 |
| 9383 | 414 | span | [19, 31] | 461 | True | None | 27 | s45_infectious_endocarditis_0037, s45_infectious_endocarditis_0048 |
| 9383 | 414 | label | [18, 31] | 488 | True | True | 27 | s45_infectious_endocarditis_0037, s45_infectious_endocarditis_0048 |
| 9384 | 424 | span | [1, 9] | 303 | True | None | 5 | s46_infectious_endocarditis_0031, s46_infectious_endocarditis_0032 |
| 9384 | 424 | label | [0, 9] | 324 | True | True | 5 | s46_infectious_endocarditis_0031, s46_infectious_endocarditis_0032 |
| 9384 | 424 | span | [11, 17] | 239 | True | None | 14 | s46_infectious_endocarditis_0033, s46_infectious_endocarditis_0034 |
| 9384 | 424 | label | [10, 17] | 271 | True | True | 14 | s46_infectious_endocarditis_0033, s46_infectious_endocarditis_0034 |
| 9384 | 424 | span | [19, 31] | 461 | True | None | 22 | s46_infectious_endocarditis_0035, s46_infectious_endocarditis_0036 |
| 9384 | 424 | label | [18, 31] | 488 | True | True | 22 | s46_infectious_endocarditis_0035, s46_infectious_endocarditis_0036 |
| 9384 | 424 | span | [19, 31] | 461 | True | None | 27 | s46_infectious_endocarditis_0036, s46_infectious_endocarditis_0046 |
| 9384 | 424 | label | [18, 31] | 488 | True | True | 27 | s46_infectious_endocarditis_0036, s46_infectious_endocarditis_0046 |

Sub-heading above the first row of a part but not in it: 2 [(965, 's03_early_warning_score_0003', 's03_early_warning_score_0004', 'Consciousness Alert CVPU'), (5039, 's24_sepsis_septic_shock_0008', 's24_sepsis_septic_shock_0009', 'Consciousness Alert CVPU')]
Label/header-only chunks: []