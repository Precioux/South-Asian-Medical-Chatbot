# Fixing flagged tables (step 3b)
Work dir = phase2/. PY=/mnt/__STORAGE__/scratch/__USERNAME__/miniconda3/envs/senv/bin/python
Do NOT open anything in out/tables_3a/ (reference answers).
Per region id: view out/tables_3b/pkg/<rid>/page.png (full resolution, Read tool); read pkg/<rid>/info.txt (failed checks, AUTO grid, PYMUPDF grid); pkg/<rid>/words.json = text-layer words with id and bbox (PDF pt, page coords). pm.png / auto.png show the two grids.
Decide the CORRECT grid by eye: rows, columns, spans, header_rows (printed header rows at the top, 0 if none), and which cell each word belongs to. You NEVER type cell text; you only choose where word ids go.
Write out/tables_3b/fix/<rid>.json, then run `$PY out/tables_3b/fix_build.py <rid> 2>&1 | grep -v warn`, check the printed grid (and <rid>.png) against the page, iterate until right.
Spec forms (all need "action","header_rows","note"):
 - auto grid is already right: {"action":"keep","base":"docling","header_rows":1,"note":"checked: correct"}
 - PyMuPDF grid is right:     {"action":"fix","base":"pymupdf","header_rows":1,"note":"..."}
 - small repair: add "moves":{"<word id>":[row,col],...} to either base
 - own grid: {"action":"fix","rows":[y0,..,yn],"cols":[x0,..,xm],"merges":[[r0,c0,r1,c1]],"header_rows":1,"moves":{},"note":"..."}  (boundaries in PDF pt; cells = rectangles between them; merges inclusive)
 - words inside the box that are not part of the table (page title, footnote below the grid, ...): "outside":{"<word id>":"reason"}
Every word must end in exactly one cell or in "outside"; no holes, no overlaps. "note" says what was wrong and what you changed. A table continued from the previous page is graded only for the rows on this page (header_rows 0 if no header is printed). A full-width title row or footnote row INSIDE the ruled frame is a row of the table (merged across); a title row at the top counts as a header row.
Reply with one short line per table: rid, keep/fix, grid size, header_rows, anything uncertain.
