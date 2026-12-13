# Table check (independent checker role)
Working directory: /mnt/__STORAGE__/scratch/__USERNAME__/ml/phase2. Python: /mnt/__STORAGE__/scratch/__USERNAME__/miniconda3/envs/senv/bin/python
These are tables from a clinical guideline; a doctor may act on a cell. Another person built a grid for each table. Check it independently and strictly. Do NOT read out/fix_v8_work/spec/ before you have formed your own view, and ignore the "notes" there.
For each table id RID in your list:
1. FIRST look at out/fix_v8_work/packets/RID/table.png and page.png (the print) and decide yourself what the rows, columns, spans, header rows and cell contents are.
2. Then run $PY - <<'X'
import json
d=json.load(open('out/fix_v8_work/built/RID.json'))
for k,t in enumerate(d['tables']):
    print('table',k,t['n_rows'],'x',t['n_cols'],'header_rows',t['header_rows'])
    for c in t['cells']: print(' ',c['row'],c['col'],(c['row_span'],c['col_span']),c['text'])
print('left outside',d['left'])
X
   and look at out/fix_v8_work/built/RID_0.png (RID_1.png if two tables). packets/RID/info.txt has all words with ids. More zoom: $PY out/fix_v8_work/zoom.py PAGE x0 y0 x1 y1 <scratch file>.png
3. Compare every cell with the print: row/column pairing (does each number sit with the item, score or drug it belongs to), spans, header rows, word order inside cells, missing or extra words, false ^ superscripts, wrong characters or signs (≥ ≤ < > ↑ ↓, underlined signs), side-by-side independent tables that must be two tables.
4. Write out/fix_v8_work/check/RID.json: {"region_id":RID,"agree":true|false,"problems":["cell r,c: ... print shows ..."],"minor":["..."]}
   agree=false for anything that changes meaning, pairing, a number, a sign, a header, or loses/adds words. Style points go in "minor". Characters that are wrong because the text layer itself is wrong (cannot be fixed by moving words) go in "problems" with the prefix "TEXTLAYER:".
   If you disagree and can, also write your corrected spec to out/fix_v8_work/check/RID.spec.json (format: see out/fix_v8_work/REVIEW.md, step 3) and test it with: $PY out/fix_v8_work/build.py RID out/fix_v8_work/check/RID.spec.json  — NOTE this overwrites built/RID.json, so afterwards run $PY out/fix_v8_work/build.py RID again to restore the original.
Do not edit anything else. Do not look at out/test_v1. Final answer: one line per table: RID, page, agree or the problem.
Side-by-side parts whose rows do not pair with each other (even inside one ruled frame) must be separate tables: no grid row may pair an item with a value that does not belong to it.
