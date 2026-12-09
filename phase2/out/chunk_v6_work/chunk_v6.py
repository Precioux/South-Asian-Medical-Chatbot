"""Step 12: chunks_v6_256.jsonl = chunk_v5.py plus (1) merged cells written in every cell they cover and marked once, (2) "<caption> (continued)" on continued tables,
(3) figure titles printed next to the figure (map_filled_v8, apply13.py), (4) figure image_path -> WebP.  Run from phase2/, senv, env BGE_M3_DIR.
usage: chunk_v6.py [outdir]  (default out; refuses to overwrite; ids kept from chunks_v5_256.jsonl)."""
import sys,os,json,re,csv,math,collections,copy,statistics
os.environ.setdefault('USE_TF','0'); os.environ.pop('HF_TOKEN',None)
from transformers import AutoTokenizer
OUT=sys.argv[1] if len(sys.argv)>1 else 'out'
TARGET,MAX=256,384; OVERLAP=0.15; MIN_TAIL=0.2
FINAL=f'{OUT}/chunks_v6_256.jsonl'; W='out/chunk_v6_work' if OUT=='out' else OUT
if OUT=='out': assert not os.path.exists(FINAL) and not os.path.exists('out/id_map_v6.csv'),'exists: '+FINAL
os.makedirs(OUT,exist_ok=True)
TOK=AutoTokenizer.from_pretrained(os.environ['BGE_M3_DIR'])
def ntok(s): return len(TOK(s,add_special_tokens=False)['input_ids']) if s else 0
def ntoks(L): return [len(x) for x in TOK(list(L),add_special_tokens=False)['input_ids']] if L else []
load=lambda p:[json.loads(l) for l in open(p,encoding='utf-8') if l.strip()]
M={r['region_id']:r for r in load(f'{OUT}/map_filled_v8.jsonl')}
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
FIG_PATH=lambda r:rel(r.get('image_webp'))
WASREAL=lambda o:o.get('title_is_real_v7',o.get('title_is_real'))     # routing of caption regions is unchanged from v5
# captions printed as a separate picture (no text layer on p385), transcribed by eye from the page image
FULL_FIG1=("Figure 1. A, Normal left ventricular (LV), left atrial, and aortic (Ao) pressure tracings are shown. DFP indicates diastolic filling period; SEP, systolic ejection period. "
  "Taken from Carabello and Grossman^7 with permission. B, Pressure gradient between pulmonary capillary wedge pressure (PCW) and left ventricle (LV) is shown for patient with MS. "
  "In this figure, left ventricular end-diastolic pressure is atypically elevated, consistent with coincident mitral regurgitation. Reproduced from Carabello and Grossman^7 with permission.")
MANUAL_CAPTION={7797:FULL_FIG1,7798:FULL_FIG1,7799:FULL_FIG1}
def cap_tokens(parts,room):
    txt=' '.join(x for x in parts if x).strip()
    if ntok(txt)<=room: return txt,False
    ws=txt.split(); lo,hi=0,len(ws)
    while lo<hi:
        m=(lo+hi+1)//2
        if ntok(' '.join(ws[:m]))<=room: lo=m
        else: hi=m-1
    return ' '.join(ws[:lo]),True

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
def vgap(a,b): return max(a['t']-b['b'],b['t']-a['b'],0)
cap_text_ok={}
for i,o in list(tables.items())+list(pics.items()):
    real=True if o['type']=='table' else bool(WASREAL(o))
    for c in caption_regions(o):
        if real and c not in holder: holder[c]=holder[i]
        elif not real and c not in holder and live[c]['page']==o['page'] and live[c]['type'] in('section_header','caption','text','list_item') and vgap(live[c],o)<=60: holder[c]=holder[i]
for i,r in live.items():   # remaining captions pointing at a table/figure with a real caption
    if i in holder or not r.get('used_as_caption'): continue
    for t in r.get('caption_for') or []:
        if t in live and (live[t]['type']=='table' or WASREAL(live[t])): holder[i]=holder[t]; break
# heading chains directly above a table / picture are the title of that object (stay with its chunk)
TITLES=collections.defaultdict(list); LIVE_ORD=sorted(live.values(),key=lambda r:(r['page'],r['order'])); POS={r['region_id']:k for k,r in enumerate(LIVE_ORD)}
for o in list(tables.values())+list(pics.values()):
    k=POS[o['region_id']]-1; chain=[]; prev=o
    while k>=0:
        r=LIVE_ORD[k]
        if r['region_id'] in caption_regions(o) and r['page']==o['page'] and r['t']<o['t']: prev=r; k-=1; continue
        if not(r['page']==o['page'] and r['type']=='section_header' and r.get('parent_id') is None and r['region_id'] not in holder and r.get('section_number')==o.get('section_number') and not r.get('used_as_caption') and (prev['t']-r['b'])<=60 and prev['t']-r['b']>=-5): break
        chain.append(r['region_id']); prev=r; k-=1
    if chain:
        for c in chain: holder[c]=holder[o['region_id']]
        TITLES[holder[o['region_id']]]+=list(reversed(chain))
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
    g=cell_grid(src); nc=src['n_cols']; rows=g[:hr]; titles=[]; real=[]; ridx=[]; trows=set()
    for ri,row in enumerate(rows):
        cs=[c for c in src['cells'] if c['row']==ri]
        nonempty=[c for c in cs if nz(c['text'])]
        if len(nonempty)==1 and nonempty[0]['col_span']==nc and hr>1: titles.append(nz(nonempty[0]['text'])); trows.add(ri)
        else: real.append(row); ridx.append(ri)
    nc_t=t['n_cols']
    fix=lambda row:(row+['']*nc_t)[:nc_t]
    real=[fix(r) for r in real]
    return titles,(real[0] if real else None),real[1:],(src['region_id'] if src is not t else None),(src,ridx,header_names(src,hr,trows))
MERGES=collections.defaultdict(dict)    # table id -> {(source table, row, col): info}, for the report
def header_names(src,hr,titlerows):
    names=[[] for _ in range(src['n_cols'])]
    for c in src['cells']:
        if c['row']<hr and c['row'] not in titlerows and nz(c['text']):
            for j in range(c['col'],min(c['col']+c['col_span'],src['n_cols'])):
                if nz(c['text']) not in names[j]: names[j].append(nz(c['text']))
    return [' / '.join(x) for x in names]
def merge_note(src,c,names,in_header,partial=False):
    cs,rs=c['col_span'],c['row_span']; bits=[]
    if cs>1:
        ns=[]
        for j in range(c['col'],min(c['col']+cs,src['n_cols'])):
            if j<len(names) and names[j] and names[j] not in ns: ns.append(names[j])
        if cs>=src['n_cols']: bits.append('applies to all columns')
        elif not in_header and len(ns)==cs: bits.append(('same for both columns ' if cs==2 else f'same for the {cs} columns ')+', '.join('"'+x+'"' for x in ns[:-1])+' and "'+ns[-1]+'"')
        else: bits.append(f'same for {cs} columns')
    if rs>1: bits.append(f'same for {rs} rows'+(', not all in this part' if partial else ''))
    return ' (merged: '+'; '.join(bits)+')'
def covering(src,ri):
    out={}
    for c in src['cells']:
        if c['row']<=ri<c['row']+c['row_span']:
            for j in range(c['col'],c['col']+c['col_span']): out[j]=c
    return out
def shown_row(owner,src,ri,names,seen,width,in_header=False,inpart=None):
    """cells of printed row ri: a merged cell gives its text in every position it covers; the note goes on the first one of this chunk (`seen`)"""
    cov=covering(src,ri); out=[]
    for j in range(width):
        c=cov.get(j); txt=nz(c['text']) if c else ''
        if txt and (c['row_span']>1 or c['col_span']>1):
            key=(src['region_id'],c['row'],c['col'])
            partial=inpart is not None and any(k not in inpart for k in range(c['row'],c['row']+c['row_span']))
            MERGES[owner][key]=dict(table=src['region_id'],row=c['row'],col=c['col'],row_span=c['row_span'],col_span=c['col_span'],text=txt,note=merge_note(src,c,names,in_header).strip())      # report: full-table form
            if key not in seen: seen.add(key); txt+=merge_note(src,c,names,in_header,partial)
        out.append(txt)
    return out
UNLINKED_TITLE={8420:8419}   # title printed above table 8420 on p420 (page image checked) but not linked as its caption
def root_caption(t):
    """caption (else the title printed above) of the first part of a continued table"""
    r=t; hops=set()
    while r.get('header_from') and r['header_from']['region_id'] not in hops:
        hops.add(r['header_from']['region_id']); r=M[r['header_from']['region_id']]
    if r is t: return None,None
    cap=nz(r.get('caption_text')) or ' '.join(nz(M[x]['text']) for x in TITLES.get(r['region_id'],[]))
    if not cap and r['region_id'] in UNLINKED_TITLE: cap=nz(M[UNLINKED_TITLE[r['region_id']]]['text'])
    return cap or None,r['region_id']
def table_chunks(t,notes=()):
    cap=nz(t.get('caption_text')); sec=sec_info(t)
    g=cell_grid(t); nc=t['n_cols']; above=['**'+nz(live[x]['text'])+'**' for x in TITLES.get(t['region_id'],[])+above_children(t['region_id'],t)]
    rcap,rid_=root_caption(t)
    if rcap:
        cont=rcap+' (continued)'
        caplines=[cont] if (not cap or cap.replace('(continued)','').strip()==rcap) else [cont,cap]
    else: caplines=[cap] if cap else []
    if t.get('show_image_only'):
        text='\n'.join(above+caplines+['See the table image.'])
        search='; '.join(dict.fromkeys(nz(c['text']) for c in t['cells'] if nz(c['text'])))
        return [dict(caption_from=rid_ if rcap else None,text=text,search=search,rows=None,part=(1,1),header_from=None,forced=[],img=rel(t.get('table_image')))]
    titles,hrow,extra,hfrom,(hsrc,hidx,names)=header_parts(t)
    off=t['header_rows'] if (t['header_rows']>0 and hfrom is None) else 0
    body=g[off:]
    head=list(above)
    if cap: head.append(cap)
    head+=['**'+x+'**' for x in titles]
    head_lines=[md_row(hrow if hrow else ['']*nc),'| '+' | '.join(['---']*nc)+' |']+[md_row(r,bold=True) for r in extra]
    body_lines=[md_row(r) for r in body]+list(notes); nrows=len(body)
    tid_=t['region_id']; show_head=list(above)+caplines+['**'+x+'**' for x in titles]
    head_text='\n'.join(head+['']+head_lines) if head else '\n'.join(head_lines)
    ht=ntok(head_text); bt=ntoks(body_lines)
    # row groups: rows tied by a row span, or under a label row (a row whose only text is one cell in column 0) stay together
    nbl=len(body_lines); spanbind=[False]*nbl; bind=[False]*nbl; lab=[False]*nbl
    for c in t['cells']:
        if c['row_span']>1:
            for k in range(max(c['row']-off,0)+1,min(c['row']-off+c['row_span']-1,nrows-1)+1): spanbind[k]=True
    for k in range(nrows-1):
        cov=[c for c in t['cells'] if c['row']<=k+off<c['row']+c['row_span'] and nz(c['text'])]
        if nc>1 and len(cov)==1 and cov[0]['col']==0 and cov[0]['row_span']==1: lab[k]=True
    hdr_txt=' '.join(hrow or [])+' '+' '.join(' '.join(r) for r in extra)
    hwords={w.lower() for w in re.findall(r'\w+',hdr_txt)}
    def hdrlike(k):          # a printed copy of the header inside the body (e.g. at a page break): its words are (nearly) all header words
        if k>=nrows or k==0: return False
        ws=[w.lower() for w in re.findall(r'\w+',' '.join(nz(x) for x in g[off+k]))]
        return len(ws)>=3 and sum(1 for w in ws if w in hwords)>=0.8*len(ws)
    def subhead(k):          # a sub-heading row: text in column 0, nothing in column 1 (e.g. "Paediatric antibiotic dosage and route"): stays with the rows under it
        if k>=nrows-1 or nc<3: return False
        r=g[off+k]; return bool(nz(r[0])) and not nz(r[1])
    cur_label=None
    for k in range(nrows):
        if lab[k]: cur_label=k; bind[k]=spanbind[k] or (k>0 and lab[k-1])     # a label row directly under another label row heads the same group
        else: bind[k]=spanbind[k] or (cur_label is not None and k>cur_label)
    for k in range(1,nrows):
        if hdrlike(k): bind[k]=True; spanbind[k]=spanbind[k]
    groups=[]
    for k in range(nbl):
        if k>0 and bind[k]: groups[-1].append(k)
        else: groups.append([k])
    parts=[]; cur=[]; ct=ht; forced=[]; lab_row=None
    def flush():
        nonlocal cur,ct,lab_row
        if cur: parts.append(dict(idx=cur,label=lab_row))
        cur=[]; ct=ht; lab_row=None
    for grp in groups:
        gt=sum(bt[k] for k in grp)
        if cur and ct+gt>MAX: flush()
        if ht+gt<=MAX or len(grp)==1: cur=cur+grp; ct+=gt; continue
        flush(); labs=[]
        for k in grp:        # the label rows at the top of the group (a label directly above another label): all are repeated
            if lab[k]: labs.append(k)
            else: break
        if len(labs)==len(grp): labs=labs[:-1]
        labk=labs or None; lt=sum(bt[k] for k in labs)
        g0,g1=grp[0],grp[-1]; nest=[False]*nbl
        for c in t['cells']:
            if c['row_span']>1:
                r0=max(c['row']-off,0); r1=min(c['row']-off+c['row_span']-1,nrows-1)
                if r1>r0 and (r0>g0 or r1<g1):
                    for k in range(r0+1,r1+1): nest[k]=True
        rest=grp[len(labs):]
        subs=[]
        for k in rest:       # a sub-group = rows tied by a nested row span (transitively); a label row stays with the row under it
            if subs and (nest[k] or lab[subs[-1][-1]] or subhead(subs[-1][-1]) or hdrlike(k)): subs[-1].append(k)
            else: subs.append([k])
        if labk: cur=list(labs); ct=ht+lt
        has=lambda:any(k not in labs for k in cur)
        def prev_sub(k0):       # the nearest sub-heading row (Adult / Paediatric ...) above row k0 inside this group: repeated at the top of a part that starts below it
            if subhead(k0) or lab[k0]: return None
            for j in range(k0-1,g0-1,-1):
                if lab[j]: return None
                if subhead(j): return j
            return None
        def start_part(first):
            nonlocal ct,lab_row
            lab_row=list(labk) if labk else None; ct=ht+lt
            sh=prev_sub(first)
            if sh is not None and sh not in labs: lab_row=(lab_row or [])+[sh]; ct+=bt[sh]
        for sg in subs:
            st=sum(bt[k] for k in sg)
            if has() and ct+st>MAX:
                flush(); start_part(sg[0])
            if ht+lt+st<=MAX or len(sg)==1:
                cur+=sg; ct+=st; continue
            for k in sg:          # the sub-group alone is over the max: split between its rows, label repeated
                if has() and ct+bt[k]>MAX:
                    mv=None
                    if cur[-1] not in labs and (subhead(cur[-1]) or lab[cur[-1]]):      # never end a part on a sub-heading / label row: it moves to the next part
                        mv=cur.pop(); ct-=bt[mv]
                    flush(); start_part(mv if mv is not None else k)
                    if mv is not None: cur.append(mv); ct+=bt[mv]
                cur.append(k); ct+=bt[k]
        forced.append('row group split')
    flush()
    if not parts: parts=[dict(idx=[],label=None)]
    def empty_part(pp): return len(pp['idx'])>0 and all(k<nrows and (lab[k] or hdrlike(k) or not any(nz(x) for x in g[off+k])) for k in pp['idx'])
    changed=True
    while changed and len(parts)>1:
        changed=False
        for pi,pp in enumerate(parts):
            if empty_part(pp) or not pp['idx']:
                if pi+1<len(parts):
                    nx=parts[pi+1]; nx['idx']=pp['idx']+nx['idx']
                    nx['label']=None if (nx['label'] and all(x in pp['idx'] for x in nx['label'])) else (pp['label'] or nx['label'])
                else:
                    pv=parts[pi-1]; pv['idx']=pv['idx']+pp['idx']
                forced.append('merged label/header-only part'); parts.pop(pi); changed=True; break
    out=[]
    for pi,pp in enumerate(parts):
        idx=pp['idx']; order=list(pp['label'] or [])+idx; lines=[body_lines[k] for k in order]
        seen=set(); notes_only=bool(idx) and all(k>=nrows for k in idx) and pi>0
        shead=[] if notes_only else [(shown_row(tid_,hsrc,ri,names,seen,hsrc['n_cols'],True)+['']*nc)[:nc] for ri in hidx]
        inpart={off+k for k in order if k<nrows}|set(range(off))
        shown=[md_row(shown_row(tid_,t,off+k,names,seen,nc,inpart=inpart)) if k<nrows else body_lines[k] for k in order]
        if notes_only: stext='\n'.join(show_head+([''] if show_head else [])+shown)
        else:
            hl=[md_row(shead[0] if shead else ['']*nc),'| '+' | '.join(['---']*nc)+' |']+[md_row(r,bold=True) for r in shead[1:]]
            stext='\n'.join((show_head+['']+hl) if show_head else hl)+('\n' if shown else '')+'\n'.join(shown)
        if idx and all(k>=nrows for k in idx) and pi>0:      # a part with notes only (footnotes below the table): no table header above it
            text='\n'.join(head+([''] if head else [])+lines)
        else: text=head_text+('\n' if lines else '')+'\n'.join(lines)
        tk=ntok(text); fl=list(forced) if pi==0 else []
        if rcap:      # compact text for search: v5 form plus the continuation caption
            ls=text.split('\n'); at=len(above); ls[at:at+(1 if cap else 0)]=caplines; text='\n'.join(ls)
        if tk>MAX: fl.append('single table row over max' if len(idx)==1 else 'over max')
        out.append(dict(caption_from=rid_ if rcap else None,compact=text,text=stext,search='',rows=((idx[0],min(idx[-1],nrows-1)) if idx and idx[0]<nrows else None),part=(pi+1,len(parts)),header_from=hfrom,forced=fl,img=None,label_row=pp['label']))
    return out

# ------------------------------------------------------------------ build all chunks
def reg_entry(r,partial=False,overlap=False,role=None):
    e=dict(region_id=r['region_id'],page=r['page'],type=r['type'],box=[round(r['l'],2),round(r['t'],2),round(r['r'],2),round(r['b'],2)])
    if partial: e['partial']=True
    if overlap: e['overlap_only']=True
    if role: e['role']=role
    return e
def printed_pages(rs):
    out=[]
    for r in sorted(rs,key=lambda r:r['page']):
        if r.get('printed_page') is not None and r['printed_page'] not in out: out.append(r['printed_page'])
    return out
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
MARK=re.compile(r'^[•o▪■➢●❖]\s+|\s+[•o▪■➢●❖]$')
def above_children(tid,t):
    return [x for x in sorted(extra_in_holder.get(tid,[]),key=lambda x:(live[x]['page'],live[x]['order'])) if live[x]['type']=='section_header' and (live[x].get('text') or '').strip() and live[x]['page']==t['page'] and live[x]['b']<=t['t']+2 and x not in TITLES.get(tid,[]) and x not in caption_regions(t)]
def table_notes(tid,t):
    """texts of child / footnote regions of a table (or of its absorbed picture) whose words are not in the cells or the caption -> printed below the table"""
    bag=collections.Counter(w[5] for c in t['cells'] for w in c['words'])+collections.Counter(nz(t.get('caption_text')).split())
    bag+=collections.Counter(x for c in t['cells'] for x in nz(c['text']).split())
    out=[]
    for rid in sorted(extra_in_holder.get(tid,[]),key=lambda x:(live[x]['page'],live[x]['order'])):
        r=live[rid]
        if r['type'] not in TEXTLIKE or not (r.get('text') or '').strip(): continue
        if rid in above_children(tid,t) or rid in TITLES.get(tid,[]): continue
        need=collections.Counter(w[5] for w in (r.get('words') or [])) or collections.Counter(nz(r['text']).split())
        if need and not (need-bag): continue
        if nz(r['text']) in nz(t.get('caption_text')) or MARK.sub('',nz(r['text'])) in nz(t.get('caption_text')): continue
        if r.get('used_as_caption') and tid in (r.get('caption_for') or []): continue
        out.append(' '.join(w[5] for w in r['words']) if r.get('words') else nz(r['text']))
    return out
for tid,t in tables.items():
    for part in table_chunks(t,[] if t.get('show_image_only') else table_notes(tid,t)):
        RAW.append(dict(kind='table',sec=t,anchor=(t['page'],t['order']),t=t,part=part,rids=[tid]+sorted(extra_in_holder.get(tid,[]))))
WRONG_LINK={5382:{5379:5376},5383:{5384:5382},3271:{3270:3272},6613:{6612:6610}}   # picture -> {region that belongs to another picture: that picture}
for pid_,m_ in WRONG_LINK.items():
    for x,owner in m_.items():
        extra_in_holder[pid_]=[y for y in extra_in_holder.get(pid_,[]) if y!=x]
        if x not in extra_in_holder.get(owner,[]) and x not in TITLES.get(owner,[]): extra_in_holder[owner]=extra_in_holder.get(owner,[])+[x]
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
        regs=[reg_entry(live[rid],role=('caption' if live[rid].get('used_as_caption') else ('title' if rid in TITLES.get(t['region_id'],[]) else None))) for rid in rids if rid in live]
        rk=min([RANK[str(cc['verified'])] for cc in t['cells']]+[RANK[str(t['verified'])]]) if t['cells'] else RANK[str(t['verified'])]
        rec['_compact']=part.get('compact')
        rec.update(type='table',region_ids=rids,regions=regs,table_id=t['region_id'],figure_id=None,words=None,text=part['text'],search_text=part['search'],
                   verified=vname(rk),show_image_only=bool(t.get('show_image_only')),image_path=part['img'],
                   parts=dict(part=part['part'][0],of=part['part'][1],rows=list(part['rows']) if part['rows'] else None,header_from=part['header_from'],**({'caption_from':part['caption_from']} if part['caption_from'] else {})),
                   overlap=None,flags=part['forced']+(['print_misaligned'] if t.get('print_misaligned') else []))
        pr=[live[x] for x in rids if x in live]
    else:
        p=c['p']; rids=c['rids']; pid=p['region_id']
        real=bool(p.get('title_is_real')); cap=nz(p.get('caption_text'))
        pp=p.get('printed_page')
        generic=f"Figure in {sec_label(p)}, page {pp if pp is not None else p['page']}"
        man=MANUAL_CAPTION.get(pid)
        text_cap=man if man else (cap if (real and cap) else generic)
        titles=[nz(live[x]['text']) for x in TITLES.get(pid,[])]
        newt=p.get('title_region_ids') or []
        cap_ids=set(caption_regions(p)) if (real and WASREAL(p)) else set()
        kids=sorted([live[x] for x in extra_in_holder.get(pid,[]) if live[x]['type'] in TEXTLIKE and (live[x].get('text') or '').strip() and x not in TITLES.get(pid,[]) and x not in cap_ids],key=lambda r:(r['page'],r['t'],r['l']))
        box=[p['l'],p['t'],p['r'],p['b']]
        outside=[r for r in kids if overlap_frac([r['l'],r['t'],r['r'],r['b']],box)<0.5]; inside=[r for r in kids if r not in outside]
        shown=[MARK.sub('',nz(' '.join(w[5] for w in r['words']) if r.get('words') else r['text'])) for r in outside]
        same=lambda a:bool(newt) and re.sub(r'\W+','',a).lower() in re.sub(r'\W+','',text_cap).lower()
        lines=[x for x in titles if x!=text_cap and not same(x)]+[text_cap]+[x for x in shown if x and x!=text_cap and not same(x)]
        text='\n'.join(lines)
        child_text=nz(p.get('text_inside')); ocr=nz(p.get('ocr_text')) if p.get('ocr_text') else ''
        have=collections.Counter(child_text.split())
        extra_in=[nz(r['text']) for r in inside if collections.Counter(nz(r['text']).split())-have]
        search_parts=[child_text]+extra_in+[ocr]
        regs=[reg_entry(live[rid],role=('caption' if live[rid].get('used_as_caption') else ('title' if rid in TITLES.get(pid,[]) else None))) for rid in rids if rid in live]
        for x in newt:
            if x not in rids: rids=rids+[x]; regs.append(reg_entry(live[x],role='caption'))
            else:
                for e in regs:
                    if e['region_id']==x: e['role']='caption'
        rk=1 if (real and p.get('caption_source') in('text_layer','heading','section')) or not real else 0
        rec.update(type='figure',region_ids=rids,regions=regs,table_id=None,figure_id=p['region_id'],words=None,text=text,search_text='',_search_parts=search_parts,
                   verified=vname(rk),show_image_only=False,image_path=FIG_PATH(p),parts=None,overlap=None,
                   flags=[f"figure_class:{p['figure_class']}"]+([] if (real or man) else ['generic_caption'])+(['caption_transcribed_from_image'] if man else [])+(['shown_text_from_children:%d'%len(outside)] if outside else [])+(['title_from_adjacent_text'] if newt else [])+(['nested_in:%s'%p['nested_in']] if p.get('nested_in') else []))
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
    compact=rec.pop('_compact',None)
    head=f"{ch_}{path}\n{compact or rec['text']}"
    sp=rec.pop('_search_parts',None)
    if sp is not None or rec['search_text']:
        parts=sp if sp is not None else [rec['search_text']]
        srch,capped=cap_tokens(parts,512-ntok(head)-1)
        rec['search_text']=srch
        if capped: rec['flags']=rec['flags']+['search_text_capped']
    rec['embed_text']=head+(f"\n{rec['search_text']}" if rec['search_text'] else '')
    rec['tokens']=ntok(rec['text']); rec['embed_tokens']=ntok(rec['embed_text'])
    del rec['_pr']
# ------------------------------------------------------------------ stable ids: keep the id of every chunk that still exists
OLD=[json.loads(l) for l in open(f'{OUT}/chunks_v5_256.jsonl',encoding='utf-8')]
def own_of(c): return frozenset(e['region_id'] for e in c['regions'] if not e.get('overlap_only'))
prefix=lambda cid:cid.rsplit('_',1)[0]
used=set(); newid={}; how={}
for kind,key in(('table','table_id'),('figure','figure_id')):
    oldg=collections.defaultdict(list); newg=collections.defaultdict(list)
    for c in OLD:
        if c['type']==kind: oldg[c[key]].append(c)
    for c in chunks:
        if c['type']==kind: newg[c[key]].append(c)
    for k,ncs in newg.items():
        ocs=sorted(oldg.get(k,[]),key=lambda c:(c['parts']['part'] if c['parts'] else 0))
        for i,c in enumerate(ncs):
            if i<len(ocs): newid[c['chunk_id']]=ocs[i]['chunk_id']; used.add(ocs[i]['chunk_id']); how[c['chunk_id']]=ocs[i]
oldt=[c for c in OLD if c['type']=='text']; cand=[]
for c in chunks:
    if c['type']!='text': continue
    o=own_of(c)
    for oc in oldt:
        j=len(o&own_of(oc))/max(1,len(o|own_of(oc)))
        if j>=0.5: cand.append((j,c['chunk_id'],oc['chunk_id']))
cand.sort(key=lambda x:(-x[0],x[1]))
oldby={c['chunk_id']:c for c in OLD}
for j,nid,oid in cand:
    if nid in newid or oid in used: continue
    newid[nid]=oid; used.add(oid); how[nid]=oldby[oid]
maxk=collections.defaultdict(int)
for c in OLD: maxk[prefix(c['chunk_id'])]=max(maxk[prefix(c['chunk_id'])],int(c['chunk_id'].rsplit('_',1)[1]))
rows=[]
for c in chunks:
    old=how.get(c['chunk_id'])
    if c['chunk_id'] in newid: nid=newid[c['chunk_id']]
    else:
        pf=prefix(c['chunk_id']); maxk[pf]+=1; nid=f"{pf}_{maxk[pf]:04d}"
    c['chunk_id']=nid
    if old is None: change='new chunk'
    else:
        diffs=[f for f in ('text','search_text','region_ids','parts') if old.get(f)!=c.get(f)]
        change='unchanged' if not diffs else 'modified: '+', '.join(diffs)
    rows.append((old['chunk_id'] if old else '',nid,change))
newids={c['chunk_id'] for c in chunks}
for oc in OLD:
    if oc['chunk_id'] not in newids:
        reason='removed'
        if oc['type']=='text' and all(M[r]['excluded'] for r in own_of(oc)): reason='removed: all regions now excluded (reference list)'
        rows.append((oc['chunk_id'],'',reason))
import csv as _csv
with open(f'{OUT}/id_map_v6.csv','w',newline='',encoding='utf-8') as f:
    w=_csv.writer(f); w.writerow(['old_chunk_id','new_chunk_id','change']); w.writerows(rows)
print('id map:',collections.Counter(r[2].split(':')[0] for r in rows))
# ------------------------------------------------------------------ write
with open(FINAL,'w',encoding='utf-8') as f:
    for rec in chunks: f.write(json.dumps(rec,ensure_ascii=False,separators=(',',':'))+'\n')
by_t=collections.defaultdict(list)
for c in chunks:
    if c['type']=='table': by_t[c['table_id']].append(c['chunk_id'])
json.dump([dict(table=t,page=M[t]['page'],chunks=by_t[t],cells=sorted(v.values(),key=lambda x:(x['table'],x['row'],x['col']))) for t,v in sorted(MERGES.items()) if not M[t].get('show_image_only')],
          open(f'{W}/merged_cells.json','w'),indent=1,ensure_ascii=False)
json.dump(dict(absorbed_pictures=absorbed,n_chunks=len(chunks)),open(f'{W}/build_info.json','w'),indent=1)
print('chunks',len(chunks),collections.Counter(c['type'] for c in chunks))
