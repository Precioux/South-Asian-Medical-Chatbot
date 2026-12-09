# Item 3: cell boxes of the 34 image tables

Method: ruling lines when their count equals the grid (5 tables: box = rectangle between lines, `ruled_lines`); else Tesseract 5.5.4 word boxes aligned with the cell texts (`ocr_words` = union of the matched words); empty cells from the row/column bands (`row_col_lines`). All clamped inside the table box (asserted).

| table | page | cells | boxed now | ruled | ocr_words | row_col | still without box (of which empty cells) |
|---|---|---|---|---|---|---|---|
| 389 | 17 | 15 | 12 | 0 | 12 | 0 | 3 (0) |
| 451 | 19 | 10 | 10 | 10 | 0 | 0 | 0 (0) |
| 9380 | 21 | 36 | 23 | 0 | 20 | 3 | 13 (0) |
| 866 | 34 | 18 | 10 | 0 | 10 | 0 | 8 (0) |
| 867 | 34 | 48 | 44 | 0 | 43 | 1 | 4 (0) |
| 965 | 43 | 73 | 36 | 0 | 20 | 16 | 37 (4) |
| 971 | 43 | 15 | 15 | 15 | 0 | 0 | 0 (0) |
| 974 | 44 | 18 | 18 | 18 | 0 | 0 | 0 (0) |
| 1031 | 47 | 55 | 16 | 0 | 13 | 3 | 39 (8) |
| 3189 | 159 | 50 | 41 | 0 | 41 | 0 | 9 (0) |
| 9379 | 169 | 3 | 2 | 0 | 2 | 0 | 1 (0) |
| 3300 | 170 | 46 | 44 | 0 | 43 | 1 | 2 (0) |
| 5039 | 252 | 73 | 73 | 73 | 0 | 0 | 0 (0) |
| 6051 | 298 | 13 | 12 | 0 | 12 | 0 | 1 (0) |
| 6052 | 298 | 11 | 9 | 0 | 9 | 0 | 2 (0) |
| 9381 | 304 | 30 | 17 | 0 | 14 | 3 | 13 (2) |
| 7127 | 353 | 36 | 36 | 0 | 35 | 1 | 0 (0) |
| 7129 | 354 | 36 | 30 | 0 | 30 | 0 | 6 (0) |
| 7668 | 379 | 18 | 16 | 0 | 16 | 0 | 2 (0) |
| 7803 | 386 | 16 | 16 | 0 | 16 | 0 | 0 (0) |
| 9382 | 410 | 35 | 27 | 0 | 27 | 0 | 8 (0) |
| 8269 | 411 | 69 | 57 | 0 | 57 | 0 | 12 (2) |
| 8274 | 412 | 85 | 71 | 0 | 71 | 0 | 14 (0) |
| 8276 | 413 | 35 | 28 | 0 | 28 | 0 | 7 (0) |
| 8280 | 413 | 44 | 42 | 0 | 42 | 0 | 2 (0) |
| 9383 | 414 | 58 | 50 | 0 | 50 | 0 | 8 (0) |
| 8420 | 420 | 35 | 28 | 0 | 28 | 0 | 7 (0) |
| 8423 | 421 | 69 | 57 | 0 | 57 | 0 | 12 (2) |
| 8427 | 422 | 85 | 71 | 0 | 71 | 0 | 14 (0) |
| 8429 | 423 | 35 | 27 | 0 | 27 | 0 | 8 (0) |
| 8432 | 423 | 44 | 40 | 0 | 40 | 0 | 4 (0) |
| 9384 | 424 | 58 | 53 | 0 | 53 | 0 | 5 (0) |
| 8809 | 443 | 75 | 73 | 0 | 68 | 5 | 2 (0) |
| 9022 | 452 | 30 | 30 | 30 | 0 | 0 | 0 (0) |

Total: 1377 cells, 1134 now have a box (146 ruled lines, 955 OCR words, 33 row/column bands), **243 still without a box** (18 empty cells): the cell text was not found by the OCR (shaded rows, white text on colour, single letters I/B/C of Class/Level columns) and the table has no ruling lines. Cell boxes of OCR tables are approximate (word union), not ruling lines.