"""page_text_v9 / tables_v5 / map_filled_v4 from v8 / v4 / v3 (run from phase2/, senv). usage: apply9.py [outdir]. Never overwrites in out/.
1. the 34 `auto` tables -> `reviewed` (builder grid, checked blind: compare.json)
2. tables whose PRINT is misaligned -> show_image_only + picture of the table (out/tables_v5_images/)
3. word order: words whose order in the map differs from the printed line order (number / sign / unit / label) -> reordered
4. errata v2 (new file), candidates v9 (new file)."""
import sys,json,csv,os,re,copy,collections
sys.path.insert(0,'out/fix_v9_work'); sys.path.insert(0,'out/fix_v8_work')
from lib9 import *
from order_lib import lines_of,printed,NUMRE,SIGN,UNIT
OUT=sys.argv[1] if len(sys.argv)>1 else 'out'
FINAL={k:f'{OUT}/{k}' for k in ('page_text_v9.jsonl','tables_v5.jsonl','map_filled_v4.jsonl')}
IMGDIR=f'{OUT}/tables_v5_images'; ERR=f'{OUT}/guideline_errata_v2.csv'; CAND=f'{OUT}/guideline_errata_candidates_v9.csv'
if OUT=='out':
    for f in list(FINAL.values())+[ERR,CAND]: assert not os.path.exists(f),'exists: '+f
LOG=W if OUT=='out' else OUT
os.makedirs(IMGDIR,exist_ok=True)
PT=load('out/page_text_v8.jsonl'); TV=load('out/tables_v4.jsonl')
P9={r['region_id']:copy.deepcopy(r) for r in PT}; T5={t['region_id']:copy.deepcopy(t) for t in TV}
M4={r['region_id']:copy.deepcopy(r) for r in M}
FIGS={o['region_id']:o for o in load('out/figures_v1.jsonl')}
SEL=json.load(open(f'{W}/selection.json'))['selected']
BUILT={i:json.load(open(f'{W}/built/{i}.json')) for i in SEL}
MIS=json.load(open(f'{W}/misaligned.json'))          # {region_id: {"page":..,"what":..,"source":..}}
MIS={int(k):v for k,v in MIS.items()}
rec=lambda p,w:[p,*[round(v,2) for v in w['bbox']],w['text']]
WI=lambda ws:dict(count=len(ws),words=[dict(x0=w[1],y0=w[2],x1=w[3],y1=w[4],text=w[5]) for w in sorted(ws,key=lambda w:(w[2],w[1]))])
def shape_of(cells,nr,nc,hr): return (nr,nc,hr,sorted((c['row'],c['col'],c['row_span'],c['col_span'],c['text']) for c in cells))

# ---- 1. reviewed tables
NEXT=max(M4)+1; tlog=[]; newids=[]; taken=collections.defaultdict(set); status='reviewed'
for i in SEL:
    d=BUILT[i]; m=M4[i]; t=T5[i]; before=shape_of(m['cells'],m['n_rows'],m['n_cols'],m['header_rows']); kinds=[]
    assert not d['unsuper'],('unsuper needs retext',i)
    if d['verdict']=='fixed':
        old_vf={tuple(w[1:5]) for c in m['cells'] if c['verified'] is False for w in c['words']}
        orig=copy.deepcopy(m)
        for k,g in enumerate(d['tables']):
            cells=[]
            for c in g['cells']:
                ws=[rec(d['page'],w) for w in c['words']]
                for w in c['words']:
                    if w['owner']!=i: taken[w['owner']].add((tuple(round(v,2) for v in w['bbox']),i))
                vf=False if any(tuple(w[1:5]) in old_vf for w in ws) else status
                cells.append(dict(row=c['row'],col=c['col'],row_span=c['row_span'],col_span=c['col_span'],box=[round(v,2) for v in c['box']],text=c['text'],verified=vf,words=ws))
            allw=[w for c in cells for w in c['words']]; box=[round(v,2) for v in g['box']]
            common=dict(n_rows=g['n_rows'],n_cols=g['n_cols'],header_rows=g['header_rows'],header_row_index=list(range(g['header_rows'])),verified=status,checks_failed={})
            if k==0:
                m.update(common,cells=cells,grid_box=box); m.pop('words_outside_cells',None)
                t.update(common,box=box,outside_words=[],checks_passed=['same_columns_per_row','words_exactly_once'],words_inside=WI(allw),
                         cells=[{k2:v for k2,v in c.items() if k2!='words'} for c in cells])
            else:
                rid=NEXT; NEXT+=1; newids.append(rid); note=f'split from table {i} (independent table printed in the same ruled frame, with its own header row)'
                n=copy.deepcopy(orig); n.pop('words_outside_cells',None); n.pop('referenced_by',None)
                n.update(common,region_id=rid,order=round(orig['order']+0.01*k,2),l=box[0],t=box[1],r=box[2],b=box[3],grid_box=box,cells=cells,source='table_split',
                         docling_ref=None,caption_of=None,continues_from=None,continues_to=None,header_from=None,caption_region_ids=[],caption_text=None,
                         notes=[note],split_from=i,words_inside=WI(allw))
                M4[rid]=n
                tn=copy.deepcopy(T5[i]); tn.pop('referenced_by',None)
                tn.update(common,region_id=rid,order=n['order'],l=box[0],t=box[1],r=box[2],b=box[3],box=box,source='table_split',docling_ref=None,caption_of=None,
                          continues_from=None,continues_to=None,header_from=None,captions=[],captions_added=[],outside_words=[],notes=[note],split_from=i,
                          checks_passed=['same_columns_per_row','words_exactly_once'],words_inside=WI(allw),cells=[{k2:v for k2,v in c.items() if k2!='words'} for c in cells])
                T5[rid]=tn
    else:
        hr=d['tables'][0]['header_rows']
        for x in (m,t):
            x['header_rows']=hr; x['header_row_index']=list(range(hr)); x['verified']=status
            for c in x['cells']:
                if c['verified']=='auto': c['verified']=status
    after=shape_of(m['cells'],m['n_rows'],m['n_cols'],m['header_rows'])
    if len(d['tables'])>1: kinds.append(f"split into {len(d['tables'])}")
    if before[0:2]!=after[0:2]: kinds.append(f'rows/cols {before[0]}x{before[1]} -> {after[0]}x{after[1]}')
    if sorted(x[:4] for x in before[3] if x[2:4]!=(1,1))!=sorted(x[:4] for x in after[3] if x[2:4]!=(1,1)): kinds.append('spans')
    if before[2]!=after[2]: kinds.append(f'header rows {before[2]} -> {after[2]}')
    bt=collections.Counter(x[4] for x in before[3] if x[4]); at=collections.Counter(x[4] for x in after[3] if x[4])
    if len(d['tables'])>1 or bt!=at: kinds.append('words moved between cells')
    tlog.append((d['page'],i,status,d['verdict'],'; '.join(kinds)))
for rid,s in taken.items():
    r=M4[rid]; gone={b for b,_ in s}
    if r.get('words') is None: continue
    r['words']=[w for w in r['words'] if tuple(w[1:5]) not in gone]
    tid=sorted(s)[0][1]
    if r['words']: r['words_partly_in_table']=tid
    else: r['in_table']=tid
for i,t in T5.items():
    hf=t.get('header_from')
    if hf and T5[hf['region_id']]['header_rows']!=hf['header_rows']:
        hf['header_rows']=T5[hf['region_id']]['header_rows']; M4[i]['header_from']=dict(hf)

# ---- 2. print misaligned -> show_image_only + picture of the table
imglog=[]
def table_image(rid):
    r=M4[rid]; gb=r['grid_box']; bx=[min(gb[0],r['l']),min(gb[1],r['t']),max(gb[2],r['r']),max(gb[3],r['b'])]
    path=f'{IMGDIR}/{rid}.png'; render(r['page'],[bx[0]-12,bx[1]-12,bx[2]+12,bx[3]+12],path,maxpx=2400)
    return path
for rid,info in sorted(MIS.items()):
    assert M4[rid]['type']=='table'
    path=table_image(rid)
    for D in (M4,T5):
        D[rid]['show_image_only']=True; D[rid]['table_image']=path
        D[rid]['print_misaligned']=info['what']
    imglog.append((M4[rid]['page'],rid,info.get('source',''),info['what'],path))

# ---- 3. word order (printed line order) for numbers / signs / units / labels
BUL={'o','-','▪','•','■','➢','●','❖','_','–'}
def moved(a,b):
    import difflib
    sm=difflib.SequenceMatcher(None,[tuple(x[1:5]) for x in a],[tuple(x[1:5]) for x in b],autojunk=False); keep=set()
    for i,j,n in sm.get_matching_blocks(): keep.update(range(i,i+n))
    return [a[i] for i in range(len(a)) if i not in keep]
wo=[]; cand_marker=0
nz=lambda s:re.sub(r'\s+',' ',s or '').strip()
for i,r in M4.items():
    if r.get('excluded'): continue
    if r.get('words') is not None and len(r['words'])>1 and r['type'] not in('table','picture','page_background'):
        ws=r['words']; pw=printed(ws)
        if pw!=ws:
            mv=moved(ws,pw)
            if all(w[5] in BUL for w in mv): cand_marker+=1; continue
            new=' '.join(w[5] for w in pw); old=r['text']; wjoin=nz(' '.join(w[5] for w in ws)); how='text and words'
            if nz(old)==wjoin: pass
            elif nz(old)==nz(new): how='words only (text was already in printed order)'
            else: how='text and words (text differed from both)'
            r['words']=pw
            if how=='text and words' or how.startswith('text and words (text'):
                r['text']=new
                if i in P9: P9[i]['text']=new
            wo.append((r['page'],i,'region: '+how,old,new,'|'.join(w[5] for w in mv)))
    for c in r.get('cells') or []:
        ws=c['words']
        if len(ws)<2: continue
        pw=printed(ws)
        if pw!=ws:
            mv=moved(ws,pw)
            if all(w[5] in BUL for w in mv): cand_marker+=1; continue
            old=c['text']; new=nz(' '.join(w[5] for w in pw)); c['words']=pw; c['text']=new
            for tc in T5[i]['cells']:
                if (tc['row'],tc['col'])==(c['row'],c['col']): tc['text']=new
            wo.append((r['page'],i,f"cell {c['row']},{c['col']}",old,new,'|'.join(w[5] for w in mv)))
textchg=[]
for i,o in FIGS.items():
    ids=o.get('text_inside_region_ids') or []
    if not ids or not M4[i].get('text_inside'): continue
    new='\n'.join(M4[c]['text'] for c in sorted(ids,key=lambda c:M4[c]['order']))
    if new!=M4[i]['text_inside']: textchg.append((M4[i]['page'],i,'text_inside rebuilt from child regions')); M4[i]['text_inside']=new
    if i in P9 and P9[i].get('text_inside')!=M4[i]['text_inside']: P9[i]['text_inside']=M4[i]['text_inside']

# ---- write
srt=lambda D:sorted(D.values(),key=lambda r:(r['page'],r['order']))
def dump(path,rows,src):
    first=open(src,encoding='utf-8').readline()
    sep=(', ',': ') if first.startswith('{"') and '": ' in first[:60] else (',',':')
    open(path,'w',encoding='utf-8').write(''.join(json.dumps(r,ensure_ascii=False,separators=sep)+'\n' for r in rows))
dump(FINAL['page_text_v9.jsonl'],srt(P9),'out/page_text_v8.jsonl')
T5rows=[]
for t in TV:
    T5rows.append(T5[t['region_id']]); T5rows+=[T5[i] for i in newids if T5[i]['split_from']==t['region_id']]
dump(FINAL['tables_v5.jsonl'],T5rows,'out/tables_v4.jsonl')
dump(FINAL['map_filled_v4.jsonl'],srt(M4),'out/map_filled_v3.jsonl')

# ---- checks (Rules A and B)
for name,A,B in (('page_text',{r['region_id']:r for r in PT},P9),('tables',{r['region_id']:r for r in TV},T5),('map',BY,M4)):
    assert set(A)<=set(B)
    for i,a in A.items():
        b=B[i]
        for f in ('page','l','t','r','b','region_id','docling_ref','parent_id','caption_of','type','continues_from'): assert a.get(f)==b.get(f),(name,i,f)
        assert set(a)-set(b)<={'words_outside_cells'},(name,i,set(a)-set(b))
    for i,b in B.items():
        for f in ('parent_id','caption_of','continues_from','continues_to','in_table','split_from','words_partly_in_table','duplicate_of'):
            if b.get(f) is not None: assert b[f] in M4,(name,i,f)
        for x in b.get('refs') or []: assert all(t in M4 for t in x['targets'])
        for x in b.get('referenced_by') or []: assert x['region_id'] in M4
    cnt={f:(sum(a.get(f) is not None for a in A.values()),sum(b.get(f) is not None for b in B.values())) for f in ('parent_id','caption_of','continues_from','docling_ref')}
    print(name,len(A),'->',len(B),cnt)
def placed(D):
    c=collections.Counter()
    for r in D.values():
        for w in (r.get('words') or [])+(r.get('words_outside_cells') or []): c[(w[0],tuple(w[1:5]),w[5])]+=1
        for cl in r.get('cells') or []:
            for w in cl['words']: c[(w[0],tuple(w[1:5]),w[5])]+=1
    return c
a=placed(BY); b=placed(M4)
print('words',sum(a.values()),'->',sum(b.values()),'missing',sum((a-b).values()),'extra',sum((b-a).values()))
assert not (a-b) and not (b-a)
for i,t in T5.items():
    assert [(c['row'],c['col'],c['text']) for c in t['cells']]==[(c['row'],c['col'],c['text']) for c in M4[i]['cells']],i
    occ=collections.Counter((x,y) for c in t['cells'] for x in range(c['row'],c['row']+c['row_span']) for y in range(c['col'],c['col']+c['col_span']))
    assert i not in SEL+newids or (len(occ)==t['n_rows']*t['n_cols'] and max(occ.values())==1),('grid',i)
# page text equals map text for text regions
for i,p in P9.items():
    if M4[i]['type'] not in('table','picture','page_background') and 'text' in p: assert nz(p['text'])==nz(M4[i]['text']),('page_text vs map',i)

# ---- errata v2 + candidates v9
def wcsv(path,h,rows):
    with open(path,'w',newline='',encoding='utf-8') as f: w=csv.writer(f); w.writerow(h); w.writerows(rows)
old=list(csv.DictReader(open('out/guideline_errata.csv',encoding='utf-8')))
cand=list(csv.DictReader(open('out/guideline_errata_candidates_v8.csv',encoding='utf-8')))
NEW=json.load(open(f'{W}/errata_new.json'))      # [{"page","table_or_text","printed","conflicts_with","kept_as_printed","status"}]
moved_c=[c for c in cand if c['table'] in('6871','6873') and ('mg' in c['as_printed'] and 'esmolol' in c['as_printed'] or 'glyceryl' in c['as_printed'] or 'nitroprusside' in c['as_printed'])]
glasgow=[c for c in cand if c['table']=='3797']
assert len(moved_c)==3 and len(glasgow)==1,(len(moved_c),len(glasgow))
H=['page','table_or_text','printed','conflicts_with','kept_as_printed','status']
rows=[[r['page'],r['table_or_text'],r['printed'],r['conflicts_with'],r['kept_as_printed'],''] for r in old]+[[n[h] for h in H] for n in NEW]
wcsv(ERR,H,rows)
rest=[c for c in cand if c not in moved_c and c not in glasgow]
wcsv(CAND,list(cand[0].keys()),[[c[k] for k in cand[0].keys()] for c in rest])

def wl(n,h,r): wcsv(f'{LOG}/{n}',h,r)
wl('changes9_tables.csv',['page','region_id','verified','verdict','changes'],tlog)
wl('changes9_word_order.csv',['page','region_id','where','before','after','moved_words'],wo)
wl('changes9_show_image_only.csv',['page','region_id','source','what','image'],imglog)
wl('changes9_text_inside.csv',['page','region_id','change'],textchg)
print('new table ids',newids,'| tables',len(TV),'->',len(T5rows),'| word order fixes',len(wo),'| bullet-only moves left',cand_marker,'| show_image_only',sorted(MIS))
print('verified',collections.Counter(str(t['verified']) for t in T5rows))
print('errata rows',len(old),'->',len(rows),'| candidates',len(cand),'->',len(rest))
