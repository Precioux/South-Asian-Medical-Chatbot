
#### Text-layer tables (20)
| tool | cell acc | loose acc | exact | header | rows | cols | spans | nums changed | missing | misplaced | s/table |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Docling (text layer) | 0.808 | 0.808 | 10/20 | 12/15 | 18 | 17 | 15 | 0 | 21 | 5 | 0.02 |
| PyMuPDF lines (text layer) | 0.695 | 0.695 | 12/20 | 13/15 | 13 | 16 | 17 | 0 | 53 | 7 | 0.09 |
| Camelot lattice (text layer) | 0.656 | 0.656 | 12/20 | 11/15 | 14 | 14 | 19 | 0 | 55 | 21 | 1.02 |
| Camelot stream (text layer) | 0.481 | 0.481 | 4/20 | 7/15 | 5 | 19 | 11 | 5 | 0 | 50 | 0.35 |
| MinerU 2.5 (a) | 0.832 | 0.866 | 5/20 | 13/15 | 18 | 18 | 16 | 4 | 6 | 7 | 4.29 |
| MinerU 2.5 (b) | 0.807 | 0.807 | 9/20 | 11/15 | 18 | 18 | 16 | 5 | 0 | 13 | 4.29 |

#### Image tables (5)
| tool | cell acc | loose acc | exact | header | rows | cols | spans | nums changed | missing | misplaced | s/table |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Docling (own) | 0.000 | 0.000 | 0/5 | 0/3 | 0 | 0 | 1 | 0 | 160 | 0 | 0.00 |
| PyMuPDF lines (own) | 0.000 | 0.000 | 0/5 | 0/3 | 0 | 0 | 1 | 0 | 160 | 0 | 0.01 |
| Camelot lattice (own) | 0.000 | 0.000 | 0/5 | 0/3 | 0 | 0 | 1 | 0 | 160 | 0 | 0.86 |
| Camelot stream (own) | 0.000 | 0.000 | 0/5 | 0/3 | 0 | 0 | 1 | 0 | 160 | 0 | 0.22 |
| MinerU 2.5 (a) | 0.556 | 0.791 | 0/5 | 3/3 | 3 | 4 | 3 | 1 | 0 | 0 | 8.14 |

#### All 25
| tool | cell acc | loose acc | exact | header | rows | cols | spans | nums changed | missing | misplaced | s/table |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Docling (text layer) | 0.646 | 0.646 | 10/25 | 12/18 | 18 | 17 | 16 | 0 | 181 | 5 | 0.02 |
| PyMuPDF lines (text layer) | 0.556 | 0.556 | 12/25 | 13/18 | 13 | 16 | 18 | 0 | 213 | 7 | 0.07 |
| Camelot lattice (text layer) | 0.525 | 0.525 | 12/25 | 11/18 | 14 | 14 | 20 | 0 | 215 | 21 | 0.99 |
| Camelot stream (text layer) | 0.385 | 0.385 | 4/25 | 7/18 | 5 | 19 | 12 | 5 | 160 | 50 | 0.33 |
| MinerU 2.5 (a) | 0.777 | 0.851 | 5/25 | 16/18 | 21 | 22 | 19 | 5 | 6 | 7 | 5.06 |