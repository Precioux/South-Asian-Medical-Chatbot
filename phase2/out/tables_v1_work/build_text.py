"""Step 3b part A: automatic text-layer tables (no review by eye) -> out/tables_v1_work/text.json, extended.json, header_changes.json."""
import sys,json,collections,re
sys.path.insert(0,'out/tables_3b')
from lib import *
W='out/tables_v1_work'
auto=json.load(open('out/tables_3b/auto.json'))
def segments(page):
    S=[]
    for d in PDF[page-1].get_drawings():
        for it in d['items']:
            if it[0]=='l' and (abs(it[1].x-it[2].x)<1 or abs(it[1].y-it[2].y)<1): S.append((min(it[1].x,it[2].x),min(it[1].y,it[2].y),max(it[1].x,it[2].x),max(it[1].y,it[2].y)))
            elif it[0]=='re' and (it[1].width<4 or it[1].height<4): S.append(tuple(it[1]))
    return [s for s in S if max(s[2]-s[0],s[3]-s[1])>6]
def touch(a,b,tol=2.5): return a[0]<=b[2]+tol and b[0]<=a[2]+tol and a[1]<=b[3]+tol and b[1]<=a[3]+tol
def frame(t):
    """bbox of the ruling lines connected to the lines inside the table box."""
    S=segments(t['page']); b=t['box']
    comp=[s for s in S if inside(s,(b[0]-3,b[1]-3,b[2]+3,b[3]+3))]; rest=[s for s in S if s not in comp]
    grow=bool(comp)
    while grow:
        grow=False
        for s in rest[:]:
            if any(touch(s,c) for c in comp): comp.append(s); rest.remove(s); grow=True
    if not comp: return None,[]
    return [min(s[0] for s in comp),min(s[1] for s in comp),max(s[2] for s in comp),max(s[3] for s in comp)],comp
def merge_vals(v,tol=3):
    out=[]
    for x in sorted(v):
        if not out or x-out[-1]>tol: out.append(x)
    return out
def add_rows(t,old,new,comp,added):
    """rows for the words the extension adds above/below the docling grid: one band per pair of ruling lines,
    split by the vertical lines that cross the band (else one cell over all columns)."""
    hs=merge_vals([s[1] for s in comp if s[3]-s[1]<4]+[new[1],new[3]]); n_cols=shape(t['cells'])[1]
    cols=[]
    for j in range(n_cols):
        bx=[c['box'] for c in t['cells'] if c['c']==j and c['cs']==1 and c['box']]
        cols.append((min(b[0] for b in bx),max(b[2] for b in bx)) if bx else None)
    rows={'above':[],'below':[]}
    for y0,y1 in zip(hs,hs[1:]):
        ws=[w for w in added if y0<=centre(w['bbox'])[1]<y1]
        if not ws: continue
        side='above' if centre(ws[0]['bbox'])[1]<old[1] else 'below'
        vs=merge_vals([s[0] for s in comp if s[2]-s[0]<4 and s[1]<(y0+y1)/2<s[3]]+[new[0],new[2]])
        cells=[]
        for x0,x1 in zip(vs,vs[1:]):
            js=[j for j,cc in enumerate(cols) if cc and x0<=(cc[0]+cc[1])/2<x1]
            if js: cells.append(dict(c=js[0],cs=js[-1]-js[0]+1,box=[round(v,2) for v in (x0,y0,x1,y1)],rs=1))
        if len(vs)==2 or not cells: cells=[dict(c=0,cs=n_cols,rs=1,box=[round(v,2) for v in (new[0],y0,new[2],y1)])]
        rows[side].append(cells)
    if rows['above']:
        for c in t['cells']: c['r']+=len(rows['above'])
        for i,cs in enumerate(rows['above']): t['cells']+=[dict(c,r=i) for c in cs]
    n=shape(t['cells'])[0]
    for i,cs in enumerate(rows['below']): t['cells']+=[dict(c,r=n+i) for c in cs]
    t['cells']=fill_holes(t['cells'])
    return len(rows['above']),len(rows['below'])
_sp={}
def styles(page):
    if page not in _sp:
        pg=PDF[page-1]
        spans=[(s['bbox'],bool(s['flags']&16) or 'bold' in s['font'].lower(),re.sub(r'(?i)[-,]?(bold|italic|oblique|mt|ps)','',s['font'].split('+')[-1]),s['size'],bool(s['flags']&2))
               for b in pg.get_text('dict')['blocks'] for l in b.get('lines',[]) for s in l['spans'] if s['text'].strip()]
        fills=[(d['rect'],tuple(round(v,2) for v in d['fill'])) for d in pg.get_drawings() if d.get('fill') and d['rect'].width>8 and d['rect'].height>5 and sum(d['fill'])<2.95]
        _sp[page]=(spans,fills)
    return _sp[page]
def header_rule(t):
    """leading rows printed bold, or in another font / size (>=1 pt) / fill than the rows below them."""
    spans,fills=styles(t['page']); byid={w['id']:w for w in t['words']}
    nr=shape(t['cells'])[0]; rows=[[] for _ in range(nr)]; fl=[set() for _ in range(nr)]
    for c in t['cells']:
        for i in c['word_ids']:
            cx,cy=centre(byid[i]['bbox'])
            s=next((s for s in spans if s[0][0]-.5<=cx<=s[0][2]+.5 and s[0][1]<=cy<=s[0][3]),None)
            if s: rows[c['r']].append(s[1:4])
            if byid[i]['text'] not in '•▪-':
                f=next((col for rc,col in reversed(fills) if rc.x0<=cx<=rc.x1 and rc.y0<=cy<=rc.y1),None); fl[c['r']].add(f)
    bold=lambda v: sum(x[0] for x in v)/len(v)
    k=0; why=[]
    while k<nr-1:
        a=rows[k]; body=[x for r in rows[k+1:] for x in r]
        if not a or not body: break
        reason=None
        if bold(a)>=0.8 and bold(body)<0.5: reason='bold'
        elif abs(statistics.median(x[2] for x in a)-statistics.median(x[2] for x in body))>=1: reason='size'
        elif collections.Counter(x[1] for x in a).most_common(1)[0][0] not in {x[1] for x in body}: reason='font'
        else:
            below=set().union(*fl[k+1:])
            if fl[k] and None not in fl[k] and not (fl[k]&below): reason='fill'
        if not reason: break
        why.append(reason); k+=1
    if k:                       # a header cell spanning rows pulls them in
        k=max([k]+[c['r']+c['rs'] for c in t['cells'] if c['r']<k])
    return k,why
import statistics
extended=[]; changes=[]; out=[]
for t in auto:
    t['map_box']=list(t['box'])
    if t['image_table']: continue
    note=[]
    if t['source']!='table_in_picture':
        f,comp=frame(t)
        if f:
            old=t['box']; new=[min(old[0],f[0]),min(old[1],f[1]),max(old[2],f[2]),max(old[3],f[3])]
            grown=max(old[0]-new[0],old[1]-new[1],new[2]-old[2],new[3]-old[3])>6
            if grown and not any(o is not t and o['page']==t['page'] and touch(new,o['box'],-4) for o in auto):
                key=lambda w:(tuple(w['bbox']),w['text'])
                have={key(w) for w in t['words']}; words=words_in(t['page'],new); added=[w for w in words if key(w) not in have]
                if added:
                    t['box']=[round(v,2) for v in new]; t['words']=words
                    a,b=add_rows(t,old,new,comp,added)
                    extended.append(dict(region_id=t['region_id'],page=t['page'],map_box=old,box=t['box'],words_added=len(added),rows_added_above=a,rows_added_below=b,text=join(added)[:300]))
                    note.append(f'box extended to the ruled frame ({len(added)} words, rows added above {a}, below {b})')
    t['missing'],t['dup']=assign(t['cells'],t['words'])
    t['n_rows'],t['n_cols'],holes,over=shape(t['cells'])
    before=t['header_rows']; t['header_rows'],why=header_rule(t)
    if before!=t['header_rows']: changes.append(dict(region_id=t['region_id'],page=t['page'],docling=before,rule=t['header_rows'],why=why))
    t['header_why']=why; t['auto_notes']=note
    out.append(t)
json.dump(out,open(W+'/text.json','w'),ensure_ascii=False)
json.dump(extended,open(W+'/extended.json','w'),indent=1,ensure_ascii=False)
json.dump(changes,open(W+'/header_changes.json','w'),indent=1)
print('text tables',len(out))
for e in extended: print('extended',e['page'],e['region_id'],e['words_added'],e['rows_added_above'],e['rows_added_below'],e['text'][:90])
print('header changed',len(changes),collections.Counter((c['docling'],c['rule']) for c in changes))
for t in out:
    if t['region_id'] in (1215,1716,1991,6450,2303,2305,5363,9377,9378): print(t['page'],t['region_id'],f"{t['n_rows']}x{t['n_cols']}",'header',t['header_rows'],t['header_why'],'missing',len(t['missing']))
