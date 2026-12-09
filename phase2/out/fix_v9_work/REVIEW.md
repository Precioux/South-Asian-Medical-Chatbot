# Table review (builder role)
Working directory: /mnt/__STORAGE__/scratch/__USERNAME__/ml/phase2. Python: /mnt/__STORAGE__/scratch/__USERNAME__/miniconda3/envs/senv/bin/python
These are tables from a clinical guideline; a doctor may act on a cell. Every table of your list was built automatically and never reviewed.
For each table id RID in your list:
1. Look at out/fix_v9_work/packets/RID/table.png (the print, high resolution), page.png (context), current.png (current grid, red; cell label row,col) and read info.txt (current cells with word ids, drawn ruling lines, all words with ids and coordinates).
   More zoom: $PY out/fix_v9_work/zoom.py PAGE x0 y0 x1 y1 <your scratch file>.png   (PDF points). Zoom whenever a rule line, a sign or a small character is not clearly readable.
2. Compare EVERY cell with the print: number of rows and columns, merged cells (spans), header rows, and which cell each word is in; word order inside the cell; words that belong to the table but are outside it (e.g. a row below the box) and words that do not belong to it; false ^ superscript marks.
   If the table continues from or to another page (see info.txt), look at that page too (zoom.py).
3. Write out/fix_v9_work/spec/RID.json, one of:
   {"region_id":RID,"verdict":"correct","notes":"..."}                          (grid, spans, header rows and every word are right)
   {"region_id":RID,"verdict":"header","header_rows":1,"notes":"..."}           (only the number of header rows is wrong)
   {"region_id":RID,"verdict":"fixed","notes":"what was wrong","unsuper":[ids],"tables":[
       {"cols":[x0,x1,...],"rows":[y0,y1,...],"header_rows":1,
        "merges":[[row,col,row_span,col_span]],      # 0-based
        "moves":{"17":[row,col]},                    # only for words whose centre is not in the right grid rectangle
        "exclude":[ids],                             # words inside the grid area that are not table content
        "order":{"row,col":[ids]}                    # only if the default order (lines top to bottom, then left to right) is wrong in that cell
       }]}
   cols/rows are the boundary positions in PDF points (use the drawn lines); a word goes to the grid rectangle holding its centre.
   TEXT IS NEVER TYPED: you only choose boundaries and word ids. "unsuper" removes ^ marks from words that are NOT printed as superscripts.
   Two independent tables printed side by side (or one under the other with their own titles/headers) must be TWO entries in "tables" (the first keeps the id).
4. Run: $PY out/fix_v9_work/build.py RID   Check the printed grid and look at out/fix_v9_work/built/RID_0.png (and _1) against the print. Repeat until every cell is right. (Run it for "correct" verdicts too.)
Rules: a visual row of the print is a row; keep a bulleted list that sits in one ruled cell as ONE cell; do not invent rows for line wraps. Where no ruling line separates items but the print pairs them side by side (score and its percentage, item and its points), give each pair its own row so the pairing is correct. A title bar inside the ruled frame is a full-width row (a header row). header_rows counts rows that are printed column headers/titles; 0 if none is printed.
Do not edit anything outside out/fix_v9_work/spec/ and built/. Do not look at out/test_v1. Final answer: one line per table: RID, page, verdict, what was changed, anything uncertain.
Side-by-side independence also applies inside ONE ruled frame: if the left columns (e.g. risk indicator + points) and the right columns (e.g. total score + mortality) have rows that do not pair with each other, make them two tables (each with its own header rows), so no reader can pair a left item with a right value.

Also: if the PRINT ITSELF is misaligned (text of one column does not sit on the line of the item it belongs to, so a reader would pair the wrong things even though the grid copies the print), add "print_misaligned": true and say where in "notes". Do not repair the print.
Do not read out/fix_v9_work/blind/ or any out/test_* folder.
