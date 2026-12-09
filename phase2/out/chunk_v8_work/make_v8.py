"""Step 14: chunks_v8 = chunks_v7 + (1,2) titles/footnotes printed inside table pictures, typed from the page images, (3) chunks whose search_text was cut are split so nothing is cut,
(4) errata for the two damaged p419 lines (guideline_errata_v4.csv), (5) the two arrow-only chunks removed.  Run from phase2/, senv, env BGE_M3_DIR; needs uncapped.py and ../chunk_v7_work/panels.py.
usage: make_v8.py [outdir]  (default out; refuses to overwrite)."""
import sys,os,json,re,csv,copy,glob
os.environ.setdefault('USE_TF','0'); os.environ.pop('HF_TOKEN',None)
from transformers import AutoTokenizer
OUT=sys.argv[1] if len(sys.argv)>1 else 'out'
TOK=AutoTokenizer.from_pretrained(os.environ['BGE_M3_DIR']); ntok=lambda s:len(TOK(s,add_special_tokens=False)['input_ids']) if s else 0
OLD=[json.loads(l) for l in open('out/chunks_v7_256.jsonl',encoding='utf-8')]; C=copy.deepcopy(OLD)
UNCUT=json.load(open('out/chunk_v8_work/uncapped.json',encoding='utf-8'))
F=[f'{OUT}/chunks_v8_256.jsonl',f'{OUT}/id_map_v8.csv',f'{OUT}/guideline_errata_v4.csv']; assert not any(map(os.path.exists,F)),F
def count(c): c['tokens']=ntok(c['text']); c['embed_tokens']=ntok(c['embed_text'])
def prefix_of(c):   # embed_text without its search_text
    if not c['search_text']: return c['embed_text']
    assert c['embed_text'].endswith('\n'+c['search_text']),c['chunk_id']; return c['embed_text'][:-len(c['search_text'])-1]
# ---- (1,2) titles above and notes below, as printed (inside the table picture, outside the table box)
ADD={965:(['**NATIONAL EARLY WARNING SCORE 2 (NEWS-2)**'],[]),
     5039:(['**National Early Warning Score-2 (NEWS-2)**'],['SpO2 scale-2 is used for patient with chronic respiratory failure (high PaCO2)']),
     1031:(['**Vital Signs Direct Treatment (VSDT)**'],[]),
     3189:(['**Doses, Routes, and Uses of Common Drug**'],[]),
     866:([],['Note: dimensions: height × diameter mm','Source: Adapted from WHO-UNICEF technical specifications and guidance for oxygen therapy devices.']),
     867:([],['Notes: BS – British Standard; ISO – International Organization for Standardization; psi – pounds per square inch absolute.',
              'Source: BOC Healthcare (https://www.bochealthcare.co.uk/en/images/cylinder_data_med309965_2011_tcm409-54065.pdf, accessed 12 June 2019).']),
     6052:([],['Abbreviations: aPTT, activated partial thromboplastin time; CrCl, creatinine clearance; PCI, percutaneous coronary intervention; SC, subcutaneous.'])}
for tid,(top,bottom) in ADD.items():
    hit=[c for c in C if c['table_id']==tid]; assert hit,tid
    for c in hit:       # every part of a split table gets them
        pre=prefix_of(c); path,body=pre.split('\n',1)
        if top:
            if tid==3189:   # below the section heading already shown above the table
                a,b=c['text'].split('\n',1); c['text']='\n'.join([a]+top)+'\n'+b
            else: c['text']='\n'.join(top)+'\n\n'+c['text']
            body='\n'.join(top)+'\n'+body
        if bottom:
            c['text']+='\n\n'+'\n'.join(bottom); body+='\n'+'\n'.join(bottom)
        c['embed_text']=path+'\n'+body+(('\n'+c['search_text']) if c['search_text'] else '')
        c['flags']=c['flags']+['title_or_note_transcribed_from_image']; count(c)
# ---- (3) nothing of the OCR is cut
last={}
for f in glob.glob('out/chunks_v[1-6]*.jsonl')+['out/chunks_v7_256.jsonl']:   # never reuse an id of an earlier chunk file
    for c in map(json.loads,open(f,encoding='utf-8')):
        s,k=c['chunk_id'].rsplit('_',1); last[s]=max(last.get(s,0),int(k))
def new_id(old):
    s=old.rsplit('_',1)[0]; last[s]+=1; return f'{s}_{last[s]:04d}'
def fit(prefix,words):
    lo,hi=0,len(words)
    while lo<hi:
        m=(lo+hi+1)//2
        if ntok(prefix+'\n'+' '.join(words[:m]))<=510: lo=m
        else: hi=m-1
    return lo
def put(c,parts):   # parts = [(text, prefix, search_text)] ; first keeps the id
    out=[]; base=copy.deepcopy(c)
    for n,(text,pre,srch) in enumerate(parts):
        d=c if n==0 else copy.deepcopy(base)
        if n: d['chunk_id']=new_id(c['chunk_id'])
        d['text'],d['search_text']=text,srch; d['embed_text']=pre+'\n'+srch
        d['flags']=[x for x in d['flags'] if x!='search_text_capped']+[f'search_split:{n+1}_of_{len(parts)}']
        d['split_of']=c['chunk_id']; count(d); out.append(d)
    return out
NEW=[]
for c in C:
    if c['figure_id'] in (3247,3248):      # the two p165 panels: split between their headed blocks
        ocr=open(f"out/chunk_v7_work/ocr_p165/{c['figure_id']}.txt",encoding='utf-8').read()
        blocks=[re.sub(r'\s+',' ',re.sub(r'(\w)-\n(\w)',r'\1\2',b)).strip() for b in re.split(r'(?m)^(?=[HT]: )',ocr) if b.strip()]
        heads=c['text'].split('\n'); assert len(blocks)==len(heads),(c['figure_id'],len(blocks),len(heads))
        assert all(b[:2]==h[:2] and b[3:8]==h[3:8] for b,h in zip(blocks,heads))
        path=c['embed_text'].split('\n')[0]
        pre=lambda hs:path+'\n'+'\n'.join(hs)
        groups=[[0]]
        for i in range(1,len(blocks)):
            g=groups[-1]+[i]
            if ntok(pre([heads[j] for j in g])+'\n'+' '.join(blocks[j] for j in g))<=510: groups[-1]=g
            else: groups.append([i])
        parts=[('\n'.join(heads[j] for j in g),pre([heads[j] for j in g]),' '.join(blocks[j] for j in g)) for g in groups]
        full=re.sub(r'\s+',' ',re.sub(r'(\w)-\n(\w)',r'\1\2',ocr)).split()
        assert ' '.join(p[2] for p in parts).split()==full and all(ntok(p[1]+'\n'+p[2])<=510 for p in parts)
        NEW+=put(c,parts)
    elif 'search_text_capped' in c['flags']:
        full=UNCUT[c['chunk_id']]; pre=prefix_of(c); assert full.startswith(c['search_text'])
        sep='; ' if c['type']=='table' else ' '     # image-only table: never cut inside a cell
        rest=full.split(sep); parts=[]
        while rest:
            lo,hi=0,len(rest)
            while lo<hi:
                m=(lo+hi+1)//2
                if ntok(pre+'\n'+sep.join(rest[:m]))<=510: lo=m
                else: hi=m-1
            assert lo; parts.append((c['text'],pre,sep.join(rest[:lo]))); rest=rest[lo:]
        assert sep.join(p[2] for p in parts)==full
        NEW+=put(c,parts)
    else: NEW.append(c)
# ---- (4) errata rows for the damaged print on p419
rows=list(csv.reader(open('out/guideline_errata_v3.csv',encoding='utf-8'))); n=len(rows)-1
err=[('419','406','regions {r}, major criteria (b), second bullet','3 j ≥4 w w ≥1 apart).','p409 prints: All of 3 or a majority of ≥4 separate cultures of blood (with first and last samples drawn ≥1 h apart)','3 j ≥4'),
     ('419','406','region {r}, minor criteria, vascular signs, last bullet','J w ’','p409 prints: Janeway’s lesions','J w ’')]
M=[json.loads(l) for l in open('out/map_filled_v8.jsonl',encoding='utf-8')]
P=[r for r in M if r['page']==419]
first=next(r for r in P if '3 j' in (r.get('text') or '') or re.match(r'•\s*3\s+j',r.get('text') or ''))
regs=[[first['region_id'],8377,8378],[8395]]
for k,(pg,pp,where,printed,conf,key) in enumerate(err):
    eid=f'E{n+k+1:02d}'
    rows.append([pg,pp,where.format(r=', '.join(map(str,regs[k]))),printed,conf,'yes','printed damaged; use p409'])
    hit=[c for c in NEW if any(x in c['region_ids'] for x in regs[k])]; assert hit,eid
    for c in hit: c['errata_ids']=c['errata_ids']+[eid]
    print(eid,[c['chunk_id'] for c in hit],regs[k])
# p419: show the damaged line's fragments in the printed order
c=next(c for c in NEW if c['chunk_id']=='s46_infectious_endocarditis_0007')
a,b='• 3 j ≥4 apart).\nw\nw ≥1','• 3 j ≥4 w w ≥1\napart).'
assert c['text'].count(a)==1 and c['embed_text'].count(a)==1
c['text']=c['text'].replace(a,b); c['embed_text']=c['embed_text'].replace(a,b); count(c)
# ---- (5) arrow-only chunks
GONE=[c['chunk_id'] for c in NEW if 'decorative_no_content' in c['flags']]; assert GONE==['s48_constrictive_pericarditis_0002','s48_constrictive_pericarditis_0004']
NEW=[c for c in NEW if c['chunk_id'] not in GONE]
assert len({c['chunk_id'] for c in NEW})==len(NEW) and max(c['embed_tokens'] for c in NEW)+2<=512 and not any('search_text_capped' in c['flags'] for c in NEW)
with open(F[0],'w',encoding='utf-8') as f:
    for c in NEW: f.write(json.dumps(c,ensure_ascii=False,separators=(',',':'))+'\n')
BY={c['chunk_id']:c for c in NEW}; O={c['chunk_id'] for c in OLD}; ids=[]
for a in OLD:
    b=BY.get(a['chunk_id'])
    if b is None: ids.append((a['chunk_id'],'','removed')); continue
    d=[k for k in b if a.get(k)!=b[k]]
    ids.append((a['chunk_id'],b['chunk_id'],'unchanged' if not d else 'modified: '+', '.join(d)))
    ids+=[(a['chunk_id'],x['chunk_id'],'new: split of '+a['chunk_id']) for x in NEW if x.get('split_of')==a['chunk_id'] and x['chunk_id'] not in O]
with open(F[1],'w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['old_chunk_id','new_chunk_id','change']); w.writerows(ids)
with open(F[2],'w',newline='',encoding='utf-8') as f: csv.writer(f,lineterminator='\r\n').writerows(rows)
print('chunks',len(NEW),'removed',GONE)
for r in ids:
    if r[2]!='unchanged': c=BY.get(r[1]); print(r[1] or r[0],r[2][:40],c and (c['tokens'],c['embed_tokens']))
