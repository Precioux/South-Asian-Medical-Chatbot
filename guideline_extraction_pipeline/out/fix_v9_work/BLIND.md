# BLIND table transcription (independent checker)
Working directory: /mnt/__STORAGE__/scratch/__USERNAME__/ml/phase2. Python: /mnt/__STORAGE__/scratch/__USERNAME__/miniconda3/envs/senv/bin/python
These are tables from a clinical guideline; a doctor may act on a cell. You build your OWN grid from the page image only. Later it is compared cell by cell with a grid built by someone else, which you must never see.

STRICT: the only things you may look at are out/fix_v9_work/blind/RID/table.png and page.png, and extra renders made with
  $PY out/fix_v9_work/zoom.py PAGE x0 y0 x1 y1 <file in your scratchpad>.png      (PDF points; page image only)
Do NOT open any .jsonl, any other folder under out/, info.txt, built grids, specs, or work-log-referenced files, and do NOT extract text from the PDF (no get_text, no pdftotext). If you break this, say so in your answer.

For each table id RID (page given in your task) write out/fix_v9_work/blind/RID/grid.json:
{"region_id":RID,"tables":[{"n_rows":3,"n_cols":2,"header_rows":1,
  "cells":[{"row":0,"col":0,"row_span":1,"col_span":1,"text":"..."}, ...]}],
 "print_misaligned":false,"notes":"..."}
Rules:
- Every grid position is covered by exactly one cell (include empty cells with text ""). Indices are 0-based.
- A visual row of the print is a row; a bulleted list inside one ruled cell is ONE cell; no extra rows for line wraps. Where no ruling line separates items but the print pairs them side by side, give each pair its own row.
- A title bar inside the ruled frame is a full-width row (a header row). header_rows = number of leading rows that are printed column headers or titles (whether bold or not); 0 if none.
- Two independent tables side by side or stacked with their own headers = two entries in "tables".
- Type the text exactly as printed (spelling errors too), reading order inside the cell: top to bottom, left to right. Keep every number, sign (≥ ≤ < > ↑ ↓) and unit; zoom if unsure. Bullets may be omitted. For Khmer script cells write "KHMER".
- print_misaligned: true if the PRINT ITSELF is misaligned (text of one column does not sit on the line of the item it belongs to, so a reader would pair wrong things). Say where in notes.
Final answer: one line per table: RID, page, rows x cols, header rows, anything uncertain.
