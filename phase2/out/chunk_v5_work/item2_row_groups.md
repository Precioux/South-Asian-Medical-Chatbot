# Item 2: cuts inside row groups (audit_groups.py), v4 -> v5

Group = rows tied by a row span (transitive) or a label row with the rows under it. A cut inside a group is justified only if the group with header and repeated label cannot fit in 384 tokens (exact: the two parts merged > 384). Label + header repeated at the top of the next part is checked for each.

| table | cuts in v4 | cuts in v5 |
|---|---|---|
| 8269 | 2 | 2 |
| 8274 | 7 | 7 |
| 8276 | 3 | 3 |
| 8280 | 5 | 5 |
| 8420 | 0 | 2 |
| 8423 | 2 | 2 |
| 8427 | 7 | 7 |
| 8429 | 3 | 3 |
| 8432 | 5 | 5 |
| 9273 | 3 | 3 |
| 9277 | 4 | 4 |
| 9382 | 2 | 2 |
| 9383 | 8 | 8 |
| 9384 | 8 | 8 |

v4: 59 cuts, empty chunks [['s45_infectious_endocarditis_0011', 'only label rows'], ['s46_infectious_endocarditis_0011', 'only label rows'], ['s46_infectious_endocarditis_0043', 'no row below the header']]. v5: 61 cuts, all justified (0 not), label repeated in the next part in all (0 exceptions), label/header-only chunks [].
Every cut of v5 with group size, merged size and chunk ids: audit_groups.md.
Other changes: label rows directly above another label row head the same group; the label rows at the top of an oversize group are all repeated; a printed copy of the header inside the body (s50 9273 'Common examples | FDA ...') travels with the row above; a part with notes only has no table header above it; merged label/header-only parts: s45_0011 and its copy s46_0011 (label row only), s50_cardiovascular_drugs_pregnancy_0016 (removed, merged).