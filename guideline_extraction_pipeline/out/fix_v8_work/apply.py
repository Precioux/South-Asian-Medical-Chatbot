"""page_text_v8 / tables_v4 / map_filled_v3 from v7 / v3 / v2 (run from phase2/, senv). usage: apply.py [outdir]. Never overwrites in out/."""
import sys,json,csv,os,re,copy,collections
sys.path.insert(0,'out/fix_v8_work')
from lib8 import *
from order_spec import ORDER
OUT=sys.argv[1] if len(sys.argv)>1 else 'out'
FINAL={k:f'{OUT}/{k}' for k in ('page_text_v8.jsonl','tables_v4.jsonl','map_filled_v3.jsonl')}
if OUT=='out':
    for f in FINAL.values(): assert not os.path.exists(f),'exists: '+f
LOG=W if OUT=='out' else OUT
PT=load('out/page_text_v7.jsonl'); TV=load('out/tables_v3.jsonl')
P8={r['region_id']:copy.deepcopy(r) for r in PT}; T4={t['region_id']:copy.deepcopy(t) for t in TV}
M3={r['region_id']:copy.deepcopy(r) for r in M}
FIGS={o['region_id']:o for o in load('out/figures_v1.jsonl')}
SEL=json.load(open(f'{W}/selection.json'))['selected']
BUILT={i:json.load(open(f'{W}/built/{i}.json')) for i in SEL}
KEEP_AUTO=set(json.load(open(f'{W}/not_reviewed.json'))) if os.path.exists(f'{W}/not_reviewed.json') else set()
TEXTLIKE=lambda r:r['type'] not in('table','picture','page_background')
key=lambda p,b,t:(p,tuple(round(v,2) for v in b),t)

# ---- 1. word text changes (glyph decode; false ^ removed)
CH={}
for g in GLYPHLOG:
    if g['status']=='ok': pass
for p,ws in PW.items():
    for w in ws:
        if w['text']!=w['orig']: CH[key(p,w['bbox'],w['orig'])]=w['text']
unsup=[]
for i,d in BUILT.items():
    for wid in d['unsuper']:
        w=PW[d['page']][wid]; k=key(d['page'],w['bbox'],w['orig'])
        new=CH.get(k,w['orig']).replace('^',''); CH[k]=new; unsup.append((d['page'],i,w['orig'],new))
def retext(text,pairs):
    pos=0
    for old,new in pairs:
        for o,n in ((old,new),(norm(old),norm(new))):
            i=text.find(o,pos)
            if i<0: i=text.find(o)
            if i>=0: text=text[:i]+n+text[i+len(o):]; pos=i+len(n); break
        else: raise AssertionError(('word not in text',old,text))
    return text
def changed_words(page,ws):   # ws: list rows [p,x0,y0,x1,y1,text]; edits in place, returns pairs
    pairs=[]
    for w in ws:
        k=key(w[0],w[1:5],w[5])
        if k in CH: pairs.append((w[5],CH[k])); w[5]=CH[k]
    return pairs
def changed_dicts(page,wi):
    for w in wi['words']:
        k=key(page,(w['x0'],w['y0'],w['x1'],w['y1']),w['text'])
        if k in CH: w['text']=CH[k]
textchg=[]
for i,r in M3.items():
    if r.get('words') is not None:
        pairs=changed_words(r['page'],r['words'])
        if pairs:
            for tgt in (r,P8.get(i)):
                if tgt is None: continue
                for f in ('text','picture_text'):
                    if tgt.get(f):
                        new=retext(tgt[f],pairs)
                        if f=='text' and tgt is r: textchg.append((r['page'],i,tgt[f],new))
                        tgt[f]=new
    if r.get('words_outside_cells'): changed_words(r['page'],r['words_outside_cells'])
    for c in r.get('cells') or []:
        pairs=changed_words(r['page'],c['words'])
        if pairs:
            old=c['text']; c['text']=retext(old,pairs); textchg.append((r['page'],i,old,c['text']))
            for tc in T4[i]['cells']:
                if (tc['row'],tc['col'])==(c['row'],c['col']): tc['text']=c['text']
for D in (M3,P8,T4):
    for r in D.values():
        if isinstance(r.get('words_inside'),dict): changed_dicts(r['page'],r['words_inside'])

# ---- 2. word order inside six regions (number next to its sign / unit)
wo=[]
for i in (1561,1824,2777,5072,6293,9014):
    r=M3[i]; assert r['text']==' '.join(w[5] for w in r['words'])==P8[i]['text']
    ws=join([dict(bbox=w[1:5],text=w[5],row=w) for w in r['words']])
    r['words']=[w['row'] for w in ws]; new=' '.join(w['text'] for w in ws)
    wo.append((r['page'],i,r['text'],new)); r['text']=P8[i]['text']=new

# ---- 3. reviewed tables
NEXT=max(M3)+1; tlog=[]; newids=[]
WI=lambda ws:dict(count=len(ws),words=[dict(x0=w[1],y0=w[2],x1=w[3],y1=w[4],text=w[5]) for w in sorted(ws,key=lambda w:(w[2],w[1]))])
rec=lambda p,w:[p,*[round(v,2) for v in w['bbox']],w['text']]
def shape_of(cells,nr,nc,hr): return (nr,nc,hr,sorted((c['row'],c['col'],c['row_span'],c['col_span'],c['text']) for c in cells))
taken=collections.defaultdict(set)
for i in SEL:
    d=BUILT[i]; m=M3[i]; t=T4[i]; before=shape_of(m['cells'],m['n_rows'],m['n_cols'],m['header_rows'])
    status='auto' if i in KEEP_AUTO else 'reviewed'
    kinds=[]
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
            allw=[w for c in cells for w in c['words']]
            box=[round(v,2) for v in g['box']]
            common=dict(n_rows=g['n_rows'],n_cols=g['n_cols'],header_rows=g['header_rows'],header_row_index=list(range(g['header_rows'])),verified=status,checks_failed={})
            if k==0:
                rid=i
                m.update(common,cells=cells,grid_box=box); m.pop('words_outside_cells',None)
                t.update(common,box=box,outside_words=[],checks_passed=['same_columns_per_row','words_exactly_once'],words_inside=WI(allw),
                         cells=[{k2:v for k2,v in c.items() if k2!='words'} for c in cells])
            else:
                rid=NEXT; NEXT+=1; newids.append(rid); note=f'split from table {i} (independent table printed in the same place)'
                n=copy.deepcopy(orig); n.pop('words_outside_cells',None); n.pop('referenced_by',None)
                n.update(common,region_id=rid,order=round(orig['order']+0.01*k,2),l=box[0],t=box[1],r=box[2],b=box[3],grid_box=box,cells=cells,source='table_split',
                         docling_ref=None,caption_of=None,continues_from=None,continues_to=None,header_from=None,caption_region_ids=[],caption_text=None,
                         notes=[note],split_from=i,words_inside=WI(allw))
                M3[rid]=n
                tn=copy.deepcopy(T4[i]); tn.pop('referenced_by',None)
                tn.update(common,region_id=rid,order=n['order'],l=box[0],t=box[1],r=box[2],b=box[3],box=box,source='table_split',docling_ref=None,caption_of=None,
                          continues_from=None,continues_to=None,header_from=None,captions=[],captions_added=[],outside_words=[],notes=[note],split_from=i,
                          checks_passed=['same_columns_per_row','words_exactly_once'],words_inside=WI(allw),cells=[{k2:v for k2,v in c.items() if k2!='words'} for c in cells])
                T4[rid]=tn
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
    if d['unsuper']: kinds.append('false superscript removed')
    tlog.append((d['page'],i,status,d['verdict'],'; '.join(kinds)))
# text regions whose words went into a table
for rid,s in taken.items():
    r=M3[rid]; gone={b for b,_ in s}
    if r.get('words') is None: continue
    r['words']=[w for w in r['words'] if tuple(w[1:5]) not in gone]
    tid=sorted(s)[0][1]
    if r['words']: r['words_partly_in_table']=tid
    else: r['in_table']=tid
for i,t in T4.items():
    hf=t.get('header_from')
    if hf and T4[hf['region_id']]['header_rows']!=hf['header_rows']:
        hf['header_rows']=T4[hf['region_id']]['header_rows']; M3[i]['header_from']=dict(hf)

# ---- 4. links
FALSE=[(1716,1730),(1822,1824),(3157,3164),(3785,3788),(9103,9107)]
links=[]
for a,b in FALSE:
    assert M3[b]['continues_from']==a
    for D in (M3,P8,T4):
        if b in D and D[b].get('continues_from')==a:
            D[b]['continues_from']=None
            if D[b].get('header_from') and D[b]['header_from']['region_id']==a: D[b]['header_from']=None
        if a in D and D[a].get('continues_to')==b: D[a]['continues_to']=None
    links.append((M3[a]['page'],a,M3[b]['page'],b,'removed false continuation'))
# false figure mention inside a URL (p203)
for D in (M3,P8):
    for r in D.values():
        if r['page']==203 and r.get('refs'):
            bad=[x for x in r['refs'] if x['status']=='unresolved' and x['label']=='figure']
            assert len(bad)==1
            r['refs']=[x for x in r['refs'] if x not in bad]
            if not r['refs']: del r['refs']
            if D is M3: links.append((203,r['region_id'],'','',f"removed false mention {bad[0]['mention']!r} (inside a web address)"))
# hidden VIII. on p237
assert M3[4730]['text'].strip()=='VIII.' and M3[4730]['page']==237
M3[4730]['excluded']=True; M3[4730]['exclude_reason']='hidden text under a picture'

# "Table N" mentions
sec=lambda r:(r['chapter'],r['section_number'],r['section_title'])
TITLE=re.compile(r'^\W*table(?![a-z])[\s_\-.:(]*(\d{1,2})(?!\d)',re.I)
LIST=re.compile(r'(?<![a-z])tables?(?![a-z])\.?[\s_\-:(]*(\d{1,2}(?:\s*(?:,|and|&)\s*\d{1,2})*)(?!\d)',re.I)
targets=collections.defaultdict(list); own=collections.defaultdict(set)
for i,r in M3.items():
    if r['type']!='table': continue
    heads=[r.get('caption_text')]+[c['text'] for c in r['cells'] if c['row']==0]
    for h in heads:
        mm=TITLE.match(h or '')
        if mm:
            n=int(mm.group(1)); own[i].add(n)
            if i not in targets[(sec(r),n)]: targets[(sec(r),n)].append(i)
capids={c for r in M3.values() for c in (r.get('caption_region_ids') or [])}
mentions=[]
for r in sorted(M3.values(),key=lambda r:(r['page'],r['order'])):
    i=r['region_id']
    if r.get('excluded'): continue
    if r['type']=='table': strs=[c['text'] for c in r['cells'] if c['row']>0 or not TITLE.match(c['text'])]
    elif TEXTLIKE(r):
        t=r.get('text') or ''
        if r.get('in_table') is not None or r.get('used_as_caption') or r['type'] in('caption','document_index') or i in capids or r.get('caption_of') is not None or TITLE.match(t): continue
        strs=[t]
    else: continue
    new=[]
    for s in strs:
        for mm in LIST.finditer(s):
            for n in map(int,re.findall(r'\d+',mm.group(1))):
                if i in own and n in own[i]: continue
                cand=[x for x in targets.get((sec(r),n),[]) if x!=i]
                st='resolved' if len(cand)==1 else ('unresolved' if not cand else 'ambiguous')
                ref=dict(mention=mm.group(0),label='table',number=n,status=st,targets=cand); new.append(ref)
                mentions.append((r['page'],i,mm.group(0),n,st,cand))
                if st=='resolved':
                    for D in (M3,T4):
                        x=D[cand[0]]; x.setdefault('referenced_by',[])
                        e=dict(region_id=i,page=r['page'],mention=mm.group(0))
                        if x['referenced_by'] is None: x['referenced_by']=[]
                        if e not in x['referenced_by']: x['referenced_by'].append(e)
    if new:
        for D in (M3,P8,T4):
            if i in D: D[i]['refs']=(D[i].get('refs') or [])+new

# ---- 5. page reading order
olog=[]
for p,L in ORDER.items():
    regs=[r for r in M3.values() if r['page']==p]
    byold={r['order']:r for r in regs if r['order']==int(r['order'])}
    extra=iter(sorted((r for r in regs if r['order']!=int(r['order'])),key=lambda r:r['order']))
    seq=[next(extra) if x=='T' else byold[x] for x in L]; assert len(seq)==len(regs)
    moved=0
    for k,r in enumerate(seq):
        moved+=r['order']!=k; r['order']=k
        if 'order' in T4.get(r['region_id'],{}): T4[r['region_id']]['order']=k
    for k,r in enumerate([r for r in seq if r['region_id'] in P8]): P8[r['region_id']]['order']=k
    olog.append((p,len(seq),moved))
# figure text_inside follows its child texts and order
for i,o in FIGS.items():
    ids=o.get('text_inside_region_ids') or []
    if not ids or not M3[i].get('text_inside'): continue
    new='\n'.join(M3[c]['text'] for c in sorted(ids,key=lambda c:M3[c]['order']))
    if new!=M3[i]['text_inside']: textchg.append((M3[i]['page'],i,'text_inside (rebuilt from child regions)','')); M3[i]['text_inside']=new

# ---- write
srt=lambda D:sorted(D.values(),key=lambda r:(r['page'],r['order']))
def dump(path,rows,src):
    first=open(src,encoding='utf-8').readline()
    sep=(', ',': ') if first.startswith('{"') and '": ' in first[:60] else (',',':')
    open(path,'w',encoding='utf-8').write(''.join(json.dumps(r,ensure_ascii=False,separators=sep)+'\n' for r in rows))
dump(FINAL['page_text_v8.jsonl'],srt(P8),'out/page_text_v7.jsonl')
T4rows=[]
for t in TV:    # file order of v3; split parts follow their parent
    T4rows.append(T4[t['region_id']])
    T4rows+=[T4[i] for i in newids if T4[i]['split_from']==t['region_id']]
dump(FINAL['tables_v4.jsonl'],T4rows,'out/tables_v3.jsonl')
dump(FINAL['map_filled_v3.jsonl'],srt(M3),'out/map_filled_v2.jsonl')

# ---- checks (Rules A and B)
cut={b for _,b in FALSE}
for name,A,B in (('page_text',{r['region_id']:r for r in PT},P8),('tables',{r['region_id']:r for r in TV},T4),('map',BY,M3)):
    assert set(A)<=set(B)
    for i,a in A.items():
        b=B[i]
        for f in ('page','l','t','r','b','region_id','docling_ref','parent_id','caption_of','type'): assert a.get(f)==b.get(f),(name,i,f)
        assert b.get('continues_from')==(None if i in cut else a.get('continues_from')),(name,i,'continues_from')
        assert set(a)-set(b)<={'words_outside_cells','refs'},(name,i,set(a)-set(b))
    for i,b in B.items():
        for f in ('parent_id','caption_of','continues_from','continues_to','in_table','split_from','words_partly_in_table','duplicate_of'):
            if b.get(f) is not None: assert b[f] in M3,(name,i,f)
        for x in b.get('refs') or []: assert all(t in M3 for t in x['targets'])
        for x in b.get('referenced_by') or []: assert x['region_id'] in M3
    cnt={f:(sum(a.get(f) is not None for a in A.values()),sum(b.get(f) is not None for b in B.values())) for f in ('parent_id','caption_of','continues_from','docling_ref')}
    print(name,len(A),'->',len(B),cnt)
def placed(D):
    c=collections.Counter()
    for r in D.values():
        for w in (r.get('words') or [])+(r.get('words_outside_cells') or []): c[(w[0],tuple(w[1:5]),w[5])]+=1
        for cl in r.get('cells') or []:
            for w in cl['words']: c[(w[0],tuple(w[1:5]),w[5])]+=1
    return c
a=placed(BY); b=placed(M3)
exp=collections.Counter()
for (p,bb,t),n in a.items(): exp[(p,bb,CH.get(key(p,bb,t),t))]+=n
print('words',sum(a.values()),'->',sum(b.values()),'missing',sum((exp-b).values()),'extra',sum((b-exp).values()))
assert not (exp-b) and not (b-exp)
for i,t in T4.items():     # map and tables agree
    assert [(c['row'],c['col'],c['text']) for c in t['cells']]==[(c['row'],c['col'],c['text']) for c in M3[i]['cells']],i
    occ=collections.Counter((x,y) for c in t['cells'] for x in range(c['row'],c['row']+c['row_span']) for y in range(c['col'],c['col']+c['col_span']))
    assert i not in SEL+newids or (len(occ)==t['n_rows']*t['n_cols'] and max(occ.values())==1),('grid',i)
def wcsv(n,h,rows):
    with open(f'{LOG}/{n}','w',newline='') as f: w=csv.writer(f); w.writerow(h); w.writerows(rows)
wcsv('changes_tables.csv',['page','region_id','verified','verdict','changes'],tlog)
wcsv('changes_glyphs.csv',['page','region_id','font','glyph','before','after'],[(g['page'],g['region_id'],g['font'],g['glyph'],g['before'],g['after']) for g in GLYPHLOG if g['status']=='ok'])
wcsv('changes_unsuper.csv',['page','table','before','after'],unsup)
wcsv('changes_text.csv',['page','region_id','before','after'],textchg)
wcsv('changes_word_order.csv',['page','region_id','before','after'],wo)
wcsv('changes_links.csv',['page','region_id','to_page','to_region','change'],links)
wcsv('changes_table_refs.csv',['page','region_id','mention','number','status','targets'],mentions)
wcsv('changes_page_order.csv',['page','regions','regions_with_new_order_number'],olog)
print('new table ids',newids,'| tables',len(TV),'->',len(T4rows))
print('verified',collections.Counter(str(t['verified']) for t in T4rows))
print('table mentions',len(mentions),collections.Counter(m[4] for m in mentions))
