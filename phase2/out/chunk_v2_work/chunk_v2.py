"""Step 6: chunks_v2_256.jsonl from map_filled_v5.jsonl (run from phase2/, senv python, env BGE_M3_DIR = BGE-M3 snapshot with tokenizer.json).
usage: chunk_v2.py [outdir]  (default out; refuses to overwrite chunks_v2_256.jsonl in out/).  Rules: see archive/WORKLOG.md, Step 7 (chunking)."""
import sys,os,json,re,csv,math,collections,copy,statistics
os.environ.setdefault('USE_TF','0'); os.environ.pop('HF_TOKEN',None)
from transformers import AutoTokenizer
OUT=sys.argv[1] if len(sys.argv)>1 else 'out'
TARGET,MAX=256,384; OVERLAP=0.15; MIN_TAIL=0.2
FINAL=f'{OUT}/chunks_v2_256.jsonl'; W='out/chunk_v2_work' if OUT=='out' else OUT
if OUT=='out': assert not os.path.exists(FINAL),'exists: '+FINAL
os.makedirs(OUT,exist_ok=True)
TOK=AutoTokenizer.from_pretrained(os.environ['BGE_M3_DIR'])
def ntok(s): return len(TOK(s,add_special_tokens=False)['input_ids']) if s else 0
def ntoks(L): return [len(x) for x in TOK(list(L),add_special_tokens=False)['input_ids']] if L else []
load=lambda p:[json.loads(l) for l in open(p,encoding='utf-8') if l.strip()]
M={r['region_id']:r for r in load(f'{OUT}/map_filled_v5.jsonl')}
ERR=list(csv.DictReader(open(f'{OUT}/guideline_errata_v3.csv',encoding='utf-8')))
nz=lambda s:re.sub(r'\s+',' ',s or '').strip()
TEXTLIKE={'text','list_item','section_header','checkbox_unselected','footnote','formula','page_header','caption'}
rel=lambda p:re.sub(r'^out/','',p) if p else p
RANK={'false':0,'False':0,'auto':1,'reviewed':2,'reference':2}
def vname(rank): return {0:'false',1:'auto',2:'reviewed'}[rank]
secid=lambda r:(r['chapter'],r['section_number'],r['section_title'])
def slug(t):
    w=re.findall(r'[a-z0-9]+',(t or '').lower()); stop={'the','of','and','in','for','a','an','to'}
    w=[x for x in w if x not in stop] or w; return '_'.join(w[:3])
SECS={}
for r in sorted(M.values(),key=lambda r:(r['page'],r['order'])):
    if not r['excluded'] and secid(r) not in SECS: SECS[secid(r)]=len(SECS)
def sec_info(r):
    n=r['section_number']; t=r['section_title']
    return dict(section=(f'{n}. {t}' if n else t),section_number=n,section_title=t,chapter=r['chapter'])
def sec_label(r): return (f"section {r['section_number']} ({r['section_title']})" if r['section_number'] else f"section \"{r['section_title']}\"")
FIG_PATH=lambda r:rel(r.get('image_png'))

# ------------------------------------------------------------------ routing of non-excluded regions
live={i:r for i,r in M.items() if not r['excluded']}
tables={i:r for i,r in live.items() if r['type']=='table'}
pics={i:r for i,r in live.items() if r['type']=='picture'}
def overlap_frac(a,b):   # share of a covered by b
    x=max(0,min(a[2],b[2])-max(a[0],b[0])); y=max(0,min(a[3],b[3])-max(a[1],b[1])); A=(a[2]-a[0])*(a[3]-a[1]); return x*y/A if A>0 else 0
absorbed={}              # picture id -> table id (picture of a table that has its own grid)
for pid,p in pics.items():
    if p['figure_class']!='table': continue
    cand=[t['region_id'] for t in tables.values() if t.get('parent_id')==pid or (t['page']==p['page'] and overlap_frac(t['grid_box'],[p['l'],p['t'],p['r'],p['b']])>0.5)]
    if cand: absorbed[pid]=sorted(cand)[0]
holder={}                # region id -> id of the table/picture chunk owner
for i,r in live.items():
    if r['type']=='table': holder[i]=i
    elif r['type']=='picture': holder[i]=absorbed.get(i,i)
for i,r in live.items():
    if r['type'] in('table','picture'): continue
    pid=r.get('parent_id')
    if pid is not None and pid in live and live[pid]['type'] in('table','picture'): holder[i]=holder[pid]
    elif r.get('in_table') is not None and r['in_table'] in live: holder[i]=r['in_table']
# captions
def caption_regions(obj):
    ids=obj.get('caption_region_ids') or []
    return [c for c in ids if c in live]
cap_text_ok={}
for i,o in list(tables.items())+list(pics.items()):
    real=True if o['type']=='table' else bool(o.get('title_is_real'))
    for c in caption_regions(o):
        if real and c not in holder: holder[c]=holder[i]
for i,r in live.items():   # remaining captions pointing at a table/figure with a real caption
    if i in holder or not r.get('used_as_caption'): continue
    for t in r.get('caption_for') or []:
        if t in live and (live[t]['type']=='table' or live[t].get('title_is_real')): holder[i]=holder[t]; break
text_regions=[r for i,r in live.items() if r['type'] in TEXTLIKE and i not in holder]
extra_in_holder=collections.defaultdict(list)    # holder id -> region ids (children, captions, absorbed pictures)
for i,h in holder.items():
    if i!=h: extra_in_holder[h].append(i)
assert all(h in tables or h in pics for h in holder.values())

# ------------------------------------------------------------------ text units
def mk_words(r): return [[r['region_id'],*w[0:1],*w[1:5],w[5]] for w in (r.get('words') or [])]
class U:  # a paragraph / list item / heading (possibly several regions joined by continues_from)
    def __init__(s,r):
        s.rids=[r['region_id']]; s.type=r['type']; s.words=mk_words(r); s.partial=False; s.forced=False
        if not s.words and (r.get('text') or '').strip(): s.words=[[r['region_id'],r['page'],r['l'],r['t'],r['r'],r['b'],w] for w in r['text'].split()]
        s.page=r['page']; s.order=r['order']; s.refresh()
    def refresh(s):
        s.text=' '.join(w[6] for w in s.words); s.tok=ntok(s.text)
    def clone(s,words,partial=True):
        c=U.__new__(U); c.rids=sorted({w[0] for w in words},key=s.rids.index) if words else list(s.rids); c.type=s.type; c.words=words; c.partial=partial; c.forced=s.forced
        c.page=s.page; c.order=s.order; c.refresh(); return c
ABBR={'e.g.','i.e.','vs.','dr.','prof.','mr.','mrs.','ms.','etc.','approx.','fig.','no.','cf.','viz.','st.','sp.','spp.','al.','inc.','ca.','min.','max.','mg.','kg.','ml.'}
def sent_slices(words):
    """-> list of (i,j) word ranges, one per sentence (conservative: only cut after . ! ? followed by a capital letter / digit)"""
    out=[]; start=0; n=len(words)
    for k,w in enumerate(words):
        t=w[6]
        if k==n-1: break
        if re.search(r'[.!?]["\'’”)\]]*$',t) and t.lower() not in ABBR and not re.fullmatch(r'(\d{1,2}|[A-Za-z])\.',t) and not re.fullmatch(r'[\W_]*[.][\W_]*',t):
            nx=words[k+1][6]
            if nx[:1].isupper() or nx[:1].isdigit() or nx[:1] in '•▪-o“"': out.append((start,k+1)); start=k+1
    out.append((start,n)); return out
def split_unit(u,limit):
    """pieces of a unit that is longer than MAX: whole sentences packed up to `limit`; a single sentence longer than MAX is cut at ; or , (forced)"""
    sl=sent_slices(u.words); sents=[]
    for i,j in sl:
        c=u.clone(u.words[i:j]);
        if c.tok>MAX:
            c.forced=True; ws=c.words; cuts=[k+1 for k,w in enumerate(ws[:-1]) if w[6].endswith((';',',',':'))]
            pieces=[]; a=0
            while a<len(ws):
                b=len(ws); best=None
                # longest prefix <= limit ending at a cut (or at any word if there is no cut)
                lo=a+1
                tk=0; last=None
                for k in range(a+1,len(ws)+1):
                    t=ntok(' '.join(x[6] for x in ws[a:k]))
                    if t>limit: break
                    last=k
                    if k in cuts: best=k
                b=best or last or a+1
                pieces.append(u.clone(ws[a:b])); pieces[-1].forced=True; a=b
            sents+=pieces
        else: sents.append(c)
    pieces=[]; cur=[]; ct=0
    for s in sents:
        if cur and ct+s.tok>limit: pieces.append(cur); cur=[]; ct=0
        cur.append(s); ct+=s.tok
    if cur: pieces.append(cur)
    out=[]
    for grp in pieces:
        words=[w for s in grp for w in s.words]; c=u.clone(words); c.forced=any(s.forced for s in grp); out.append(c)
    return out
by_sec=collections.defaultdict(list)
for r in sorted(text_regions,key=lambda r:(r['page'],r['order'])): by_sec[secid(r)].append(r)

def make_text_chunks(sid,regs):
    """-> list of dict(units=[...], overlap_units=[...])"""
    units=[]; byrid={}
    for r in regs:
        prev=r.get('continues_from')
        if prev in byrid and units and units[-1] is byrid[prev] and r['type'] in('text','list_item') and units[-1].type in('text','list_item'):
            u=units[-1]; u.rids.append(r['region_id']); u.words+=mk_words(r); u.refresh(); byrid[r['region_id']]=u; continue
        u=U(r); units.append(u); byrid[r['region_id']]=u
    # atomic groups: heading(s)+next, lead-in (ends with ':') + following list items
    groups=[]; i=0
    while i<len(units):
        g=[units[i]]; i+=1
        while i<len(units):                       # a heading, or a lead-in ending with ':', pulls in what follows
            last=g[-1]
            if last.type=='section_header': g.append(units[i]); i+=1; continue
            if last.text.rstrip().endswith(':'):
                if units[i].type=='list_item':
                    j=i; items=[]
                    while j<len(units) and units[j].type=='list_item': items.append(units[j]); j+=1
                    if sum(u.tok for u in g)+sum(u.tok for u in items)<=TARGET: g+=items; i=j
                    else: g.append(units[i]); i+=1
                else: g.append(units[i]); i+=1
                continue
            break
        groups.append(g)
    # expand over-long units
    atoms=[]
    for g in groups:
        out=[]
        for k,u in enumerate(g):
            if u.tok>MAX: out+=split_unit(u,TARGET)
            else: out.append(u)
        atoms.append(out)
    chunks=[]; cur=[]; ct=0
    def close():
        nonlocal cur,ct
        if cur: chunks.append(dict(units=cur,overlap=[])); cur=[]; ct=0
    for g in atoms:
        gt=sum(u.tok for u in g)
        if gt>TARGET and len(g)>1:         # group too long for one chunk: keep its glue only for the first two units
            heads=[];
            while len(g)>1 and (g[0].type=='section_header' or g[0].text.rstrip().endswith(':')) : heads.append(g.pop(0));
            parts=[heads+[g.pop(0)]] if g else [heads]
            parts+=[[u] for u in g]
        else: parts=[g]
        for part in parts:
            pt=sum(u.tok for u in part)
            if cur and ct+pt>TARGET: close()
            cur+=part; ct+=pt
            if ct>=TARGET: close()
    close()
    # a tiny last chunk joins the previous one when it fits
    if len(chunks)>1 and sum(u.tok for u in chunks[-1]['units'])<MIN_TAIL*TARGET and sum(u.tok for u in chunks[-1]['units'])+sum(u.tok for u in chunks[-2]['units'])<=MAX:
        chunks[-2]['units']+=chunks[-1]['units']; chunks.pop()
    # overlap: whole trailing sentences of the previous chunk (about 15 % of the target)
    for k in range(1,len(chunks)):
        prev=chunks[k-1]['units']; budget=OVERLAP*TARGET; picks=[]; used=0
        for u in reversed(prev):
            if u.type=='section_header': break
            sl=sent_slices(u.words)
            for (a,b) in reversed(sl):
                s=u.clone(u.words[a:b],partial=(len(sl)>1 or u.partial));
                if used+s.tok<=budget: picks.insert(0,s); used+=s.tok
                else: break
            else: continue
            break
        if not picks:      # nothing fits in 15 %: take the last sentence if it is at most 25 % of the target
            u=prev[-1]
            if u.type!='section_header':
                a,b=sent_slices(u.words)[-1]; s=u.clone(u.words[a:b],partial=True)
                if s.tok<=0.25*TARGET: picks=[s]; used=s.tok
        if picks and used+sum(u.tok for u in chunks[k]['units'])<=MAX: chunks[k]['overlap']=picks
    return chunks

# ------------------------------------------------------------------ tables
def cell_grid(t):
    nr,nc=t['n_rows'],t['n_cols']; g=[['']*nc for _ in range(nr)]; span=[[False]*nc for _ in range(nr)]
    for c in t['cells']:
        txt=nz(c['text'])
        for i in range(c['row'],c['row']+c['row_span']):
            for j in range(c['col'],c['col']+c['col_span']):
                if j==c['col']: g[i][j]=txt          # row spans repeat the text, column spans show it once (leftmost column)
    return g
esc=lambda s:s.replace('|','\\|').replace('\n',' ')
def md_row(cells,bold=False): return '| '+' | '.join(('**'+esc(c)+'**' if bold and c else esc(c)) for c in cells)+' |'
def header_parts(t):
    """-> (titles[str], header_row[list]|None, extra_header_rows[list of rows]) from the table itself, or from header_from"""
    src=t; hr=t['header_rows']
    if hr==0 and t.get('header_from'):
        src=M[t['header_from']['region_id']]; hr=t['header_from']['header_rows']
    g=cell_grid(src); nc=src['n_cols']; rows=g[:hr]; titles=[]; real=[]
    for ri,row in enumerate(rows):
        cs=[c for c in src['cells'] if c['row']==ri]
        nonempty=[c for c in cs if nz(c['text'])]
        if len(nonempty)==1 and nonempty[0]['col_span']==nc and hr>1: titles.append(nz(nonempty[0]['text']))
        else: real.append(row)
    nc_t=t['n_cols']
    fix=lambda row:(row+['']*nc_t)[:nc_t]
    real=[fix(r) for r in real]
    return titles,(real[0] if real else None),real[1:],(src['region_id'] if src is not t else None)
def table_chunks(t,notes=()):
    cap=nz(t.get('caption_text')); sec=sec_info(t)
    g=cell_grid(t); nc=t['n_cols']
    if t.get('show_image_only'):
        text=(cap+'\n' if cap else '')+'See the table image.'
        search='; '.join(dict.fromkeys(nz(c['text']) for c in t['cells'] if nz(c['text'])))
        return [dict(text=text,search=search,rows=None,part=(1,1),header_from=None,forced=[],img=rel(t.get('table_image')))]
    titles,hrow,extra,hfrom=header_parts(t)
    if t['header_rows']>0 and hfrom is None: body=g[t['header_rows']:]
    else: body=g
    head=[]
    if cap: head.append(cap)
    head+=['**'+x+'**' for x in titles]
    head_lines=[md_row(hrow if hrow else ['']*nc),'| '+' | '.join(['---']*nc)+' |']+[md_row(r,bold=True) for r in extra]
    body_lines=[md_row(r) for r in body]+list(notes); nrows=len(body)
    head_text='\n'.join(head+['']+head_lines) if head else '\n'.join(head_lines)
    ht=ntok(head_text); bt=ntoks(body_lines)
    parts=[]; cur=[]; ct=ht; forced=[]
    for k,(ln,tk) in enumerate(zip(body_lines,bt)):
        if cur and ct+tk>MAX: parts.append(cur); cur=[]; ct=ht
        cur.append(k); ct+=tk
    if cur or not parts: parts.append(cur)
    out=[]
    for pi,idx in enumerate(parts):
        text=head_text+('\n' if idx else '')+'\n'.join(body_lines[k] for k in idx)
        if any(k>=nrows for k in idx): pass
        tk=ntok(text); fl=[]
        if tk>MAX: fl.append('single table row over max' if len(idx)==1 else 'over max')
        out.append(dict(text=text,search='',rows=((idx[0],min(idx[-1],nrows-1)) if idx and idx[0]<nrows else None),part=(pi+1,len(parts)),header_from=hfrom,forced=fl,img=None))
    return out

# ------------------------------------------------------------------ build all chunks
def reg_entry(r,partial=False,overlap=False,role=None):
    e=dict(region_id=r['region_id'],page=r['page'],type=r['type'],box=[round(r['l'],2),round(r['t'],2),round(r['r'],2),round(r['b'],2)])
    if partial: e['partial']=True
    if overlap: e['overlap_only']=True
    if role: e['role']=role
    return e
def printed_pages(rs): return sorted({r['printed_page'] for r in rs if r.get('printed_page') is not None})
def ids_of(rows):
    out=[]
    for k,row in enumerate(rows,1):
        s=row['table_or_text']; ids=set(int(x) for x in re.findall(r'(?:table|picture|region|figure|flowchart)\s+(\d{2,4})',s))|set(int(x) for x in re.findall(r'\+\s*(\d{3,4})',s))
        out.append((f'E{k:02d}',row,ids))
    return out
ERRIDS=ids_of(ERR)
RAW=[]    # chunk drafts
for sid,regs in by_sec.items():
    for ch in make_text_chunks(sid,regs):
        us=ch['units']; ov=ch['overlap']; allu=ov+us
        r0=live[us[0].rids[0]]
        RAW.append(dict(kind='text',sec=r0,anchor=(us[0].page,us[0].order),units=us,overlap=ov,rids=[x for u in allu for x in u.rids]))
def table_notes(tid,t):
    """texts of child / footnote regions of a table (or of its absorbed picture) whose words are not in the cells or the caption -> printed below the table"""
    bag=collections.Counter(w[5] for c in t['cells'] for w in c['words'])+collections.Counter(nz(t.get('caption_text')).split())
    out=[]
    for rid in sorted(extra_in_holder.get(tid,[]),key=lambda x:(live[x]['page'],live[x]['order'])):
        r=live[rid]
        if r['type'] not in TEXTLIKE or not (r.get('text') or '').strip(): continue
        need=collections.Counter(w[5] for w in (r.get('words') or []))
        if need and not (need-bag): continue
        if nz(r['text']) in nz(t.get('caption_text')): continue
        out.append(nz(r['text']))
    return out
for tid,t in tables.items():
    for part in table_chunks(t,[] if t.get('show_image_only') else table_notes(tid,t)):
        RAW.append(dict(kind='table',sec=t,anchor=(t['page'],t['order']),t=t,part=part,rids=[tid]+sorted(extra_in_holder.get(tid,[]))))
for pid,p in pics.items():
    if pid in absorbed: continue
    RAW.append(dict(kind='figure',sec=p,anchor=(p['page'],p['order']),p=p,rids=[pid]+sorted(extra_in_holder.get(pid,[]))))
for tid in tables:   # absorbed pictures are listed in the table chunks
    for c in RAW:
        if c['kind']=='table' and c['t']['region_id']==tid: c['rids']=sorted(set(c['rids'])|{p for p,t in absorbed.items() if t==tid})
RAW.sort(key=lambda c:(SECS[secid(c['sec'])],c['anchor']))
counter=collections.Counter(); chunks=[]; prevtext={}
for c in RAW:
    r0=c['sec']; sid=secid(r0); n=r0['section_number'] or 0
    cid=f"s{n:02d}_{slug(r0['section_title'])}_{counter[sid]:04d}"; counter[sid]+=1
    rec=dict(chunk_id=cid,**sec_info(r0))
    if c['kind']=='text':
        words=[w for u in c['overlap']+c['units'] for w in u.words]
        text='\n'.join(u.text for u in c['overlap']+c['units'] if u.text)
        regs=[]; seen=set()
        for u in c['overlap']+c['units']:
            for rid in u.rids:
                if rid in seen: continue
                seen.add(rid); onlyov=rid not in {x for uu in c['units'] for x in uu.rids}
                regs.append(reg_entry(live[rid],partial=u.partial,overlap=onlyov))
        rec.update(type='text',region_ids=[e['region_id'] for e in regs],regions=regs,table_id=None,figure_id=None,words=words,text=text,search_text='',
                   verified='auto',show_image_only=False,image_path=None,parts=None,
                   overlap=dict(tokens=sum(u.tok for u in c['overlap']),region_ids=sorted({x for u in c['overlap'] for x in u.rids})) if c['overlap'] else None,
                   flags=(['forced_split'] if any(u.forced for u in c['units']) else [])+(['partial_region'] if any(u.partial for u in c['units']) else []))
        pr=[live[x] for x in rec['region_ids']]
    elif c['kind']=='table':
        t=c['t']; part=c['part']; rids=[rid for rid in c['rids']]
        regs=[reg_entry(live[rid],role=('caption' if live[rid].get('used_as_caption') else None)) for rid in rids if rid in live]
        rk=min([RANK[str(cc['verified'])] for cc in t['cells']]+[RANK[str(t['verified'])]]) if t['cells'] else RANK[str(t['verified'])]
        rec.update(type='table',region_ids=rids,regions=regs,table_id=t['region_id'],figure_id=None,words=None,text=part['text'],search_text=part['search'],
                   verified=vname(rk),show_image_only=bool(t.get('show_image_only')),image_path=part['img'],
                   parts=dict(part=part['part'][0],of=part['part'][1],rows=list(part['rows']) if part['rows'] else None,header_from=part['header_from']),
                   overlap=None,flags=part['forced']+(['print_misaligned'] if t.get('print_misaligned') else []))
        pr=[live[x] for x in rids if x in live]
    else:
        p=c['p']; rids=c['rids']
        real=bool(p.get('title_is_real')); cap=nz(p.get('caption_text'))
        pp=p.get('printed_page');
        text=cap if (real and cap) else f"Figure in {sec_label(p)}, page {pp if pp is not None else p['page']}"
        child_text=nz(p.get('text_inside')); ocr=nz(p.get('ocr_text')) if p.get('ocr_text') else ''
        weak=[nz(live[x]['text']) for x in (p.get('caption_region_ids') or []) if x in live and not real and live[x].get('text')]
        search='\n'.join(x for x in (child_text,ocr) if x)
        regs=[reg_entry(live[rid],role=('caption' if live[rid].get('used_as_caption') else None)) for rid in rids if rid in live]
        rk=1 if (real and p.get('caption_source') in('text_layer','heading','section')) or not real else 0
        rec.update(type='figure',region_ids=rids,regions=regs,table_id=None,figure_id=p['region_id'],words=None,text=text,search_text=search,
                   verified=vname(rk),show_image_only=False,image_path=FIG_PATH(p),parts=None,overlap=None,
                   flags=[f"figure_class:{p['figure_class']}"]+([] if real else ['generic_caption'])+(['nested_in:%s'%p['nested_in']] if p.get('nested_in') else []))
        pr=[live[x] for x in rids if x in live]
    rec['pdf_pages']=sorted({r['page'] for r in pr}); rec['printed_pages']=printed_pages(pr)
    rec['_pr']=pr; chunks.append(rec)
# errata ids
for rec in chunks:
    ids=set(rec['region_ids'])|({rec['table_id']} if rec['table_id'] else set())|({rec['figure_id']} if rec['figure_id'] else set())
    hit=[]
    for eid,row,rids in ERRIDS:
        if rids&ids: hit.append(eid)
        elif not rids and row['page'].strip().isdigit() and int(row['page']) in rec['pdf_pages'] and rec['type']=='text':
            key=nz(re.sub(r'[“”"]','',row['printed']))[:25].lower()
            if key and key in nz(re.sub(r'[“”"]','',rec['text'])).lower(): hit.append(eid)
    rec['errata_ids']=hit
    path=f"{rec['section']}"; ch_=f"Chapter {rec['chapter']} > " if rec['chapter'] else ''
    rec['embed_text']=f"{ch_}{path}\n{rec['text']}"+(f"\n{rec['search_text']}" if rec['search_text'] else '')
    rec['tokens']=ntok(rec['text']); rec['embed_tokens']=ntok(rec['embed_text'])
    del rec['_pr']
# ------------------------------------------------------------------ write
with open(FINAL,'w',encoding='utf-8') as f:
    for rec in chunks: f.write(json.dumps(rec,ensure_ascii=False,separators=(',',':'))+'\n')
json.dump(dict(absorbed_pictures=absorbed,n_chunks=len(chunks)),open(f'{W}/build_info.json','w'),indent=1)
print('chunks',len(chunks),collections.Counter(c['type'] for c in chunks))
