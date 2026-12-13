"""Compare built grids (builder) with blind grids (independent transcription), cell by cell -> compare.json"""
import json,re,glob,os,sys
W='out/fix_v9_work'
norm=lambda s:re.sub(r'[\s•\-–—]+','',re.sub(r'\^','',s or '')).lower()
sel=json.load(open(f'{W}/selection.json'))['selected']; res={}
for rid in sel:
    b=json.load(open(f'{W}/built/{rid}.json')); g=json.load(open(f'{W}/blind/{rid}/grid.json'))
    bt,gt=b['tables'],g['tables']; out=dict(n_tables=(len(bt),len(gt)),diff=[])
    if len(bt)!=len(gt): out['diff'].append('table count %d vs %d'%(len(bt),len(gt)))
    for k,(x,y) in enumerate(zip(bt,gt)):
        if (x['n_rows'],x['n_cols'])!=(y['n_rows'],y['n_cols']): out['diff'].append(f't{k} shape {x["n_rows"]}x{x["n_cols"]} vs {y["n_rows"]}x{y["n_cols"]}')
        if x['header_rows']!=y['header_rows']: out['diff'].append(f't{k} header_rows {x["header_rows"]} vs {y["header_rows"]}')
        cx={(c['row'],c['col']):c for c in x['cells']}; cy={(c['row'],c['col']):c for c in y['cells']}
        for key in sorted(set(cx)|set(cy)):
            a,c=cx.get(key),cy.get(key)
            if a is None or c is None: out['diff'].append(f't{k} cell {key} only in {"blind" if a is None else "built"}'); continue
            if (a['row_span'],a['col_span'])!=(c['row_span'],c['col_span']): out['diff'].append(f't{k} cell {key} span {(a["row_span"],a["col_span"])} vs {(c["row_span"],c["col_span"])}')
            if norm(a['text'])!=norm(c['text']):
                if 'KHMER' in c['text'] : continue
                out['diff'].append(f't{k} cell {key} text: built={a["text"]!r} blind={c["text"]!r}')
    out['print_misaligned']=g.get('print_misaligned'); out['blind_notes']=g.get('notes'); res[rid]=out
json.dump(res,open(f'{W}/compare.json','w'),ensure_ascii=False,indent=1)
n0=[r for r,o in res.items() if not o['diff']]
print('identical:',len(n0),'of',len(res)); 
for r,o in res.items():
    if o['diff']: print(r,len(o['diff']),'diffs'); [print('   ',d[:230]) for d in o['diff'][:6]]
print('misaligned flagged by blind:',[r for r,o in res.items() if o['print_misaligned']])
