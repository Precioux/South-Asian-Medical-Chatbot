# Scan: tables whose PRINT is misaligned
Working directory: /mnt/__STORAGE__/scratch/__USERNAME__/ml/phase2.
For every (page, id) of your list in out/fix_v9_work/scan/batches.json open out/fix_v9_work/scan/<id>.png (picture of the printed table). Zoom if needed:
  /mnt/__STORAGE__/scratch/__USERNAME__/miniconda3/envs/senv/bin/python out/fix_v9_work/zoom.py PAGE x0 y0 x1 y1 <scratchpad file>.png
Question: is the PRINT ITSELF misaligned, so that a reader (or a grid that copies the lines) would pair the wrong things? Examples:
- one column's text slips a line down or up against the item/score it belongs to (known example: Glasgow Coma Scale p191, where the "Significance" text of score 4 wraps to a second line and every following significance is one score off);
- values placed between two rows, or half a line off, in an area without ruling lines, so it is unclear which row they belong to;
- a column header sitting over the wrong column; text spilling into a neighbouring cell; columns of a list that do not correspond row by row although they look paired; cut-off or overprinted text that loses meaning.
NOT a case: ordinary line wraps inside a ruled cell, centred text in a ruled cell, a table continuing over a page.
Where the content is medical you may use general knowledge to notice that a pairing is wrong (say that you did).
Look at every table of your list; do not skip. Write out/fix_v9_work/scan/result_<a|b>.json:
{"looked_at":[ids...], "misaligned":[{"region_id":..,"page":..,"severity":"wrong pairing"|"ambiguous","what":"..."}], "other_print_problems":[{"region_id":..,"page":..,"what":"..."}]}
Edit nothing else. Do not read any out/test_* folder. Final answer: the list of misaligned tables with one line each.
