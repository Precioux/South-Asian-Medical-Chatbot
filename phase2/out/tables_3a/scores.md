
### Cell accuracy, variant (a) own cell text (mean over tables; n tables per kind in header)

| tool | simple (5) | merged (7) | continued (4) | noline (2) | inpicture (2) | image (5) | overall mean | table exact | rows ok | cols ok | spans ok | header ok | nums missing | nums changed | nums misplaced | words missing | words dup | s/table |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| camelot_lattice | 0.38 | 0.43 | 0.52 | 0.00 | 0.00 | 0.00 | **0.280** | 5/25 | 8 | 8 | 16 | 5/18 | 273 | 3 | 21 | 910 | 3 | 0.81 |
| camelot_stream | 0.53 | 0.14 | 0.10 | 0.93 | 0.00 | 0.00 | **0.233** | 3/25 | 6 | 16 | 12 | 6/18 | 180 | 17 | 74 | 137 | 103 | 0.24 |
| docling | 0.94 | 0.89 | 0.71 | 0.93 | 0.00 | 0.00 | **0.625** | 5/25 | 18 | 17 | 16 | 12/18 | 185 | 8 | 9 | 366 | 18 | 0.02 |
| plumber_lines | 0.68 | 1.00 | 0.53 | 0.00 | 0.64 | 0.00 | **0.551** | 10/25 | 14 | 16 | 18 | 13/18 | 198 | 4 | 21 | 331 | 4 | 0.27 |
| plumber_text | 0.26 | 0.15 | 0.08 | 0.28 | 0.00 | 0.00 | **0.130** | 0/25 | 4 | 6 | 12 | 1/18 | 182 | 26 | 58 | 390 | 511 | 0.02 |
| pymupdf_lines | 0.68 | 1.00 | 0.54 | 0.00 | 0.64 | 0.00 | **0.552** | 11/25 | 13 | 16 | 18 | 13/18 | 217 | 4 | 7 | 400 | 4 | 0.07 |
| pymupdf_text | 0.26 | 0.15 | 0.08 | 0.28 | 0.00 | 0.00 | **0.130** | 0/25 | 4 | 6 | 12 | 1/18 | 182 | 26 | 55 | 391 | 505 | 0.08 |

### Cell accuracy, variant (b) text-layer words in cell boxes (mean over tables; n tables per kind in header)

| tool | simple (5) | merged (7) | continued (4) | noline (2) | inpicture (1) | image (0) | overall mean | table exact | rows ok | cols ok | spans ok | header ok | nums missing | nums changed | nums misplaced | words missing | words dup | s/table |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| camelot_lattice | 0.40 | 0.43 | 0.53 | 0.00 | 0.00 | nan | **0.375** | 6/19 | 8 | 8 | 14 | 6/14 | 89 | 0 | 21 | 722 | 0 | 0.84 |
| camelot_stream | 0.53 | 0.18 | 0.11 | 0.93 | 0.00 | nan | **0.327** | 3/19 | 6 | 16 | 10 | 6/14 | 5 | 1 | 70 | 77 | 0 | 0.26 |
| docling | 0.96 | 0.94 | 0.71 | 0.97 | 0.00 | nan | **0.850** | 10/19 | 18 | 17 | 14 | 12/14 | 0 | 0 | 5 | 177 | 0 | 0.02 |
| plumber_lines | 0.70 | 1.00 | 0.53 | 0.00 | 0.28 | nan | **0.679** | 11/19 | 13 | 15 | 16 | 12/14 | 34 | 0 | 21 | 261 | 0 | 0.31 |
| plumber_text | 0.27 | 0.17 | 0.10 | 0.28 | 0.00 | nan | **0.185** | 0/19 | 4 | 6 | 10 | 1/14 | 11 | 5 | 59 | 125 | 0 | 0.02 |
| pymupdf_lines | 0.70 | 1.00 | 0.53 | 0.00 | 0.28 | nan | **0.679** | 11/19 | 12 | 15 | 16 | 12/14 | 53 | 0 | 7 | 329 | 0 | 0.08 |
| pymupdf_text | 0.27 | 0.17 | 0.10 | 0.28 | 0.00 | nan | **0.185** | 0/19 | 4 | 6 | 10 | 1/14 | 11 | 5 | 56 | 125 | 0 | 0.09 |