import sys,json,os; sys.path.insert(0,'out/fix_v8_work')
from lib8 import *
U=re.compile(r'(?<![A-Za-z])(mg|g|ml|meq|mmol|[μµ]g|mcg|points?|scores?)(?![A-Za-z])|[%<>≤≥]',re.I)
regex=[i for i,t in TAB.items() if t['verified']=='auto' and any(U.search(c['text']) for c in t['cells'])]
added=[795,798,1220,2258,2504,3157,3799,5392,5501,6650,8150,1070,9273,9275]
sel=sorted(set(regex+added),key=lambda i:(TAB[i]['page'],i))
first=[3157,5837,6030,6032,6043,6049,8144,8630,9197,9275,1070,5392,5501,5908,9273]
assert all(TAB[i]['verified']=='auto' for i in sel)
for i in sel:
    r=BY[i]; p=r['page']; d=f'{W}/packets/{i}'; os.makedirs(d,exist_ok=True)
    gb=r['grid_box']; bx=[min(gb[0],r['l']),min(gb[1],r['t']),max(gb[2],r['r']),max(gb[3],r['b'])]
    around=[bx[0]-30,bx[1]-45,bx[2]+30,bx[3]+45]
    render(p,around,f'{d}/table.png',maxpx=1950)
    render(p,list(PDF[p-1].rect),f'{d}/page.png',maxpx=1500)
    boxed=[c for c in r['cells'] if c['box']]
    render(p,around,f'{d}/current.png',cells=boxed,maxpx=1950)
    ids={(tuple(w['bbox']),w['orig']):w['id'] for w in PW[p]}
    L=[f"page {p}  table {i}  size of page {PDF[p-1].rect.width:.0f}x{PDF[p-1].rect.height:.0f}  table box {[round(v,1) for v in bx]}",
       f"current: {r['n_rows']} rows x {r['n_cols']} cols, header_rows={r['header_rows']}, continues_from={r['continues_from']}, continues_to={r['continues_to']}","","CURRENT CELLS  row,col (spans) [word ids] text"]
    for c in r['cells']:
        cw=[ids[(tuple(w[1:5]),w[5])] for w in c['words']]
        byid={w['id']:w['text'] for w in PW[p]}
        L.append(f"  {c['row']},{c['col']} ({c['row_span']}x{c['col_span']}) {cw} {text_of([{'text':byid[k]} for k in cw])}")
    xs,ys=rule_lines(p,bx)
    L+=["","DRAWN VERTICAL LINES (x, y0, y1):",str(xs),"DRAWN HORIZONTAL LINES (y, x0, x1):",str(ys),"","WORDS near the table: id x0 y0 x1 y1 [current owner region] text"]
    for w in PW[p]:
        if inside(w['bbox'],around):
            own=w['owner']; tag='this table' if own==i else f"{BY[own]['type']} {own}"
            L.append(f"  {w['id']} {w['bbox'][0]:.1f} {w['bbox'][1]:.1f} {w['bbox'][2]:.1f} {w['bbox'][3]:.1f} [{tag}] {w['text']}")
    open(f'{d}/info.txt','w').write('\n'.join(L)+'\n')
rest=[x for x in sel if x not in first]
batches=[first[0:4],first[4:8],first[8:12],first[12:15]]
n=8; batches+=[rest[k:k+n] for k in range(0,len(rest),n)]
json.dump(dict(selected=sel,regex=regex,added=added,batches=batches),open(f'{W}/selection.json','w'))
print(len(sel),len(regex),len(batches),[len(b) for b in batches])
for b in batches: print([(TAB[i]['page'],i) for i in b])
