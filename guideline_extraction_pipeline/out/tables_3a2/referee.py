"""3a-2 Part A: deterministic checks + referee rules R1-R4. Cell text = text-layer words (variant b)."""
import sys,json,itertools,collections
sys.path.insert(0,'out/tables_3a')
from common import *
from score import score
TOOLS=['pymupdf_lines','docling','camelot_stream','camelot_lattice']
ORD1=['pymupdf_lines','docling','camelot_stream','camelot_lattice']; ORD2=['docling','pymupdf_lines','camelot_stream','camelot_lattice']
refs={t['rid']:t for t in json.load(open('out/tables_3a/reference_tables.json'))['tables']}
TEXT=[r for r,t in refs.items() if not t['image_table'] or r==6815]   # 6815: typed reference but has a text layer
CHECKS=['words_once','grid_shape','containment','header']
def load(tn,rid): return json.load(open(f'out/tables_3a2/tool_out/{tn}/{rid}.json'))['cells']
def centre_in(w,b): cx,cy=(w[0]+w[2])/2,(w[1]+w[3])/2; return b[0]<=cx<b[2] and b[1]<=cy<b[3]
def chk_words(rid,cells):
    n=[sum(centre_in(w['bbox'],c['box']) for c in cells) for w in table_words(rid)]
    miss=sum(x==0 for x in n); dup=sum(x>1 for x in n); return (miss==0 and dup==0), f'missing {miss}, dup {dup}'
def chk_shape(cells):
    if not cells: return False,'no cells'
    nr=max(c['r']+c['rs'] for c in cells); nc=max(c['c']+c['cs'] for c in cells)
    occ=collections.Counter((i,j) for c in cells for i in range(c['r'],c['r']+c['rs']) for j in range(c['c'],c['c']+c['cs']))
    holes=nr*nc-len(occ); over=sum(v>1 for v in occ.values())
    return (holes==0 and over==0 and nr>=2 and nc>=2), f'{nr}x{nc}, holes {holes}, overlaps {over}'
def chk_contain(rid,cells,tol=2.0):
    bad=[]
    for w in table_words(rid):
        x0,y0,x1,y1=w['bbox']; hit=[c for c in cells if centre_in(w['bbox'],c['box'])]
        if not hit: continue      # counted by words_once
        b=min(hit,key=lambda c:(c['box'][2]-c['box'][0])*(c['box'][3]-c['box'][1]))['box']
        vin=max(0,min(y1,b[3])-max(y0,b[1]))/max(y1-y0,0.1)
        if x0<b[0]-tol or x1>b[2]+tol or vin<0.7: bad.append(w['text'])
    return not bad, f'{len(bad)} words cross a cell border {bad[:4]}'
_style={}
def styles(p):
    if p not in _style:
        pg=PDF[p-1]
        spans=[(s['bbox'],bool(s['flags']&16) or 'Bold' in s['font']) for b in pg.get_text('dict')['blocks'] for l in b.get('lines',[]) for s in l['spans'] if s['text'].strip()]
        fills=[(d['rect'],d['fill']) for d in pg.get_drawings() if d.get('fill') and d['rect'].width>8 and d['rect'].height>5 and sum(d['fill'])<2.95]
        _style[p]=(spans,fills)
    return _style[p]
def is_continuation(rid):
    r=regions()[rid]; R=regions().values(); skip=('page_header','page_footer','footnote')
    here=[x for x in R if x['page']==r['page'] and x['type'] not in skip and x['region_id']!=rid]
    prev=[x for x in R if x['page']==r['page']-1 and x['type'] not in skip]
    return not any(x['b']<=r['t']+2 for x in here) and bool(prev) and max(prev,key=lambda x:x['b'])['type']=='table'
def chk_header(rid,cells):
    if is_continuation(rid): return True,'continuation'
    row0=[c for c in cells if c['r']==0 and c.get('text_words')]
    if len(row0)<2: return False,'row 0 has <2 filled cells'
    spans,fills=styles(regions()[rid]['page'])
    def inside(bb,b): return centre_in(bb,b)
    s0=[bold for c in row0 for bb,bold in spans if inside(bb,c['box'])]
    bold=bool(s0) and sum(s0)/len(s0)>=0.8
    def fill(c):
        cx,cy=(c['box'][0]+c['box'][2])/2,(c['box'][1]+c['box'][3])/2
        f=[tuple(round(v,2) for v in col) for rc,col in fills if rc.x0<=cx<=rc.x1 and rc.y0<=cy<=rc.y1]
        return f[-1] if f else None
    rest=[c for c in cells if c['r']>=1]
    f0={fill(c) for c in row0}; f1={fill(c) for c in rest}
    shaded=any(x is not None for x in f0) and not (f0&f1)
    return (bold or shaded), f'bold={bold} shaded={shaded}'
def checks(rid,cells):
    if not cells: return {k:(False,'no cells') for k in CHECKS}
    return dict(words_once=chk_words(rid,cells),grid_shape=chk_shape(cells),containment=chk_contain(rid,cells),header=chk_header(rid,cells))
def sig(cells): return frozenset((c['r'],c['c'],c['rs'],c['cs'],norm(c.get('text_words',''))) for c in cells)
def passes(ch,use): return all(ch[k][0] for k in use)
def choose(rid,C,CH,use):
    ok=lambda t: bool(C[t]) and passes(CH[t],use)
    R1=next((t for t in ORD1 if ok(t)),None); R2=next((t for t in ORD2 if ok(t)),None)
    R3=next((a for a in ORD2 for b in ORD2 if a!=b and ok(a) and sig(C[a])==sig(C[b])),None)
    cand=[t for t in ORD2 if C[t]]
    R4=max(cand,key=lambda t:sum(CH[t][k][0] for k in use)) if cand else None   # max keeps first of ORD2 on ties
    return dict(R1=R1,R2=R2,R3=R3,R4=R4)
def evaluate(rids,use,RES):
    out={}
    for rule in ('R1','R2','R3','R4'):
        acc=[];exact=0;und=[];wrong=[]
        for rid in rids:
            C,CH=RES[rid]; t=choose(rid,C,CH,use)[rule]
            if t is None: und.append(rid); acc.append(0.0); continue
            s=score(refs[rid],dict(cells=C[t],runtime_s=0),'b'); acc.append(s['cell_acc'])
            if s['table_exact']: exact+=1
            else: wrong.append((rid,t,round(s['cell_acc'],2)))
        dec=[a for r,a in zip(rids,acc) if r not in und]
        out[rule]=dict(n=len(rids),acc_all=round(sum(acc)/len(acc),3),acc_decided=round(sum(dec)/len(dec),3) if dec else None,exact=exact,undecided=und,chosen_wrong=wrong)
    return out
def diff(rid,cells):
    """cells of the chosen grid vs reference: (r,c, ref text, got text)."""
    rc={(c['r'],c['c']):c for c in refs[rid]['cells']}; tc={(c['r'],c['c']):c for c in cells}
    d=[]
    for k in sorted(set(rc)|set(tc)):
        a=rc.get(k); b=tc.get(k)
        va=None if a is None else (a['rs'],a['cs'],norm(a['text'])); vb=None if b is None else (b['rs'],b['cs'],norm(b.get('text_words','')))
        if va!=vb: d.append((k,va,vb))
    return d
if __name__=='__main__':
    RES={}
    for rid in TEXT:
        C={t:load(t,rid) for t in TOOLS}; RES[rid]=(C,{t:checks(rid,C[t]) for t in TOOLS})
    per={}
    for rid in TEXT:
        C,CH=RES[rid]
        per[rid]=dict(page=refs[rid]['page'],tools={t:dict(n=len(C[t]),checks=CH[t],**({k:v for k,v in score(refs[rid],dict(cells=C[t],runtime_s=0),'b').items() if k in('cell_acc','table_exact')})) for t in TOOLS},chosen=choose(rid,C,CH,CHECKS))
    json.dump(per,open('out/tables_3a2/checks.json','w'),indent=1,ensure_ascii=False)
    print('tool alone (20):',{t:(round(sum(per[r]['tools'][t]['cell_acc'] for r in TEXT)/len(TEXT),3),sum(per[r]['tools'][t]['table_exact'] for r in TEXT)) for t in TOOLS})
    print('rid page | per tool: acc exact failed-checks | chosen')
    for rid in TEXT:
        p=per[rid]
        print(rid,p['page'],' | '.join(f"{t[:6] if 'cam' not in t else t[8:14]} {v['cell_acc']:.2f}{'*' if v['table_exact'] else ''} "+(''.join(k[0] for k in CHECKS if not v['checks'][k][0]) or 'ok') for t,v in p['tools'].items()),'|',' '.join(f"{k}={(v or '-')[:5] if not v or 'cam' not in v else v[8:13]}" for k,v in p['chosen'].items()))
    OUT={}
    old19=[r for r in TEXT if r!=6815]
    for name,rids,use in [('all4_20',TEXT,CHECKS),('all4_19',old19,CHECKS),('no_header_20',TEXT,CHECKS[:3])]:
        OUT[name]=evaluate(rids,use,RES); print('\n##',name)
        for k,v in OUT[name].items(): print(k,v)
    # the checks applied to the reference grid itself (geometry refs): false rejections
    print('\nchecks failed by the REFERENCE grid:')
    fr={}
    for rid in TEXT:
        if refs[rid]['mode']!='geometry': continue
        cells=[dict(c,text_words=c['text']) for c in refs[rid]['cells']]
        ch=checks(rid,cells); f={k:v[1] for k,v in ch.items() if not v[0]}
        if f: fr[rid]=f; print(rid,f)
    OUT['reference_grid_fails']=fr
    json.dump(OUT,open('out/tables_3a2/rules.json','w'),indent=1,ensure_ascii=False)
    # agreed-but-wrong pairs (3a definition: any 2 of 4 identical)
    print('\nagreeing pairs that are wrong:')
    for rid in TEXT:
        C=RES[rid][0]
        for a,b in itertools.combinations(TOOLS,2):
            if C[a] and sig(C[a])==sig(C[b]) and not per[rid]['tools'][a]['table_exact']:
                print(rid,per[rid]['page'],a,b,'passes_all',passes(RES[rid][1][a],CHECKS),'diff',diff(rid,C[a])[:8])
