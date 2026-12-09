# Independent check of image tables. Work dir = phase2/. PY=/mnt/__STORAGE__/scratch/__USERNAME__/miniconda3/envs/senv/bin/python
You did not build these. Do NOT open out/tables_3a/ or out/tables_3a3/.
Per region id: FIRST view out/tables_v2_work/img/<rid>.png and zoom (`$PY out/tables_v2_work/zoom.py <rid> x0 y0 x1 y1`), noting rows, columns, spans, header rows and cell texts yourself. THEN compare with out/tables_v2_work/img/<rid>.json (cells r,c,rs,cs,text).
Then open <rid>.numdiff.json: for EVERY entry (and every number in only_claude / only_mineru) zoom in at high zoom on that cell and decide which reading is printed.
Write out/tables_v2_work/imgcheck/<rid>.json:
{"rid":N,"agree":true|false,"disagreements":[{"cell":[r,c],"kind":"text|rows|cols|spans|header|not_a_table","built":"..","printed":".."}],"numbers":[{"cell":[r,c],"claude":"..","mineru":"..","printed":"..","winner":"claude|mineru|both_wrong|same_value"}]}
If you disagree, also FIX out/tables_v2_work/img/<rid>.json so it matches the print (first copy it to <rid>.before_check.json), then run $PY out/tables_v2_work/check_img.py <rid>. Be strict about digits, units, comparators (< ≤ > ≥), decimals and superscripts. Reply with one line per table.
