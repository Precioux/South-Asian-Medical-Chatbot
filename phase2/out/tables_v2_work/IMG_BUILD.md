# Build image tables (step 3b part B). Work dir = phase2/. PY=/mnt/__STORAGE__/scratch/__USERNAME__/miniconda3/envs/senv/bin/python
Do NOT open anything in out/tables_3a/, out/tables_3a3/ (reference answers).
Per region id: view out/tables_v2_work/img/<rid>.png (the table crop; Read tool). For anything small use `$PY out/tables_v2_work/zoom.py <rid> x0 y0 x1 y1` (fractions of the crop) and view the file it prints. The draft out/tables_v2_work/mineru_raw/<rid>.json ("raw" = HTML) is only help: the page image is the truth; the draft loses superscripts and can be wrong in structure.
Write out/tables_v2_work/img/<rid>.json:
{"rid":N,"is_table":true,"header_rows":1,"continuation":false,"cells":[{"r":0,"c":0,"rs":1,"cs":1,"text":"..."}],"notes":"..."}
- every grid position covered exactly once (include empty cells with text ""; use rs/cs for merged cells; check with: $PY out/tables_v2_work/check_img.py <rid>)
- text exactly as printed; superscripts ^ (10^9), subscripts _; normalise whitespace only; bullets as • in reading order
- header_rows = printed header rows at the top (0 if none). continuation=true if it is visibly the continuation of a table from the previous page.
- if the image is not a table (figure, flowchart, photo): "is_table":false, "cells":[], say what it is in notes.
- anything unreadable: write your best reading and list the cell in notes.
Reply with one line per table: rid, grid, header_rows, uncertain cells.
Step 3c additions: these are tables Docling labelled as pictures. Treat coloured/boxed grids as tables (arrows are not cell content). A row-label column counts as a column. Printed spelling mistakes stay as printed.
For antibiotic recommendation tables use the conventions of the existing builds (e.g. out/tables_v1_work/img/8280.json for format only; never copy its text): columns Recommendations(drug) | dose | Class | Level; blue citation numbers as superscripts (^355,360); section rows span the columns.
Use your own scratchpad subfolder for any helper script.
