"""usage: build.py RID [specfile]  -> builds the spec, writes built/RID.json + RID_k.png, prints the grid."""
import sys,json; sys.path.insert(0,'out/fix_v9_work')
from lib9 import *
rid=int(sys.argv[1]); S=json.load(open(sys.argv[2] if len(sys.argv)>2 else f'{W}/spec/{rid}.json'))
r=BY[rid]; p=r['page']; assert S['region_id']==rid and S['verdict'] in('correct','header','fixed')
mine={w['id'] for w in PW[p] if w['owner']==rid}
if S['verdict']!='fixed':
    byb={(tuple(w['bbox']),w['orig']):w for w in PW[p]}
    cells=[dict(c,words=[byb[(tuple(w[1:5]),w[5])] for w in c['words']]) for c in r['cells']]
    for c in cells:
        if c['words']: c['text']=text_of(c['words']) if any(w['text']!=w['orig'] for w in c['words']) else c['text']
    tabs=[dict(box=r['grid_box'],n_rows=r['n_rows'],n_cols=r['n_cols'],header_rows=S['header_rows'] if S['verdict']=='header' else r['header_rows'],cells=cells)]
    assert not S.get('unsuper'),'unsuper needs verdict fixed'
else:
    tabs=[build_grid(p,t,S.get('unsuper',[])) for t in S['tables']]
used=collections.Counter(w['id'] for t in tabs for c in t['cells'] for w in c['words'])
assert all(v==1 for v in used.values()),('word in two cells',[k for k,v in used.items() if v>1])
byid={w['id']:w for w in PW[p]}
for k,t in enumerate(tabs):
    print(f"=== table {k}: {t['n_rows']} rows x {t['n_cols']} cols, header_rows={t['header_rows']}")
    for c in t['cells']:
        s=f"({c['row_span']}x{c['col_span']})" if (c['row_span'],c['col_span'])!=(1,1) else ''
        print(f"  {c['row']},{c['col']} {s} {c['text']}")
    if S['verdict']=='fixed':
        render(p,[t['box'][0]-30,t['box'][1]-45,t['box'][2]+30,t['box'][3]+45],f'{W}/built/{rid}_{k}.png',cells=t['cells'])
    else:
        render(p,[t['box'][0]-30,t['box'][1]-45,t['box'][2]+30,t['box'][3]+45],f'{W}/built/{rid}_{k}.png',cells=[c for c in t['cells'] if c['box']])
left=sorted(mine-set(used)); taken=sorted((i,byid[i]['owner'],byid[i]['text']) for i in used if byid[i]['owner']!=rid)
print('words of the old table now OUTSIDE every grid:',[(i,byid[i]['text']) for i in left])
print('words TAKEN from other regions:',taken)
bad=[t for t in taken if BY[t[1]]['type']=='table']
if bad: print('WARNING: words taken from ANOTHER TABLE:',bad)
for k,t in enumerate(tabs):
    er=[i for i in range(t['n_rows']) if not any(c['text'] for c in t['cells'] if c['row']<=i<c['row']+c['row_span'])]
    ec=[j for j in range(t['n_cols']) if not any(c['text'] for c in t['cells'] if c['col']<=j<c['col']+c['col_span'])]
    if er or ec: print('table',k,'empty rows',er,'empty cols',ec)
json.dump(dict(region_id=rid,page=p,verdict=S['verdict'],tables=tabs,left=left,unsuper=S.get('unsuper',[]),notes=S.get('notes','')),open(f'{W}/built/{rid}.json','w'),ensure_ascii=False)
