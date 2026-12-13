"""Step 13: chunks_v7_256.jsonl = chunks_v6 with (1) p165 panels as figure chunks with image, headings and OCR in search_text, (2) Class/Level carried over the page break (p411, p421),
(3) "Pediatric defibrillation" moved from the p167 figure chunk to the paragraph it heads, (4) two arrow-only chunks flagged.  Ids kept.  Run from phase2/, senv, env BGE_M3_DIR.
usage: make_v7.py [outdir]  (default out; refuses to overwrite). Needs panels.py to have run."""
import sys,os,json,re,csv,collections,copy
os.environ.setdefault('USE_TF','0'); os.environ.pop('HF_TOKEN',None)
from transformers import AutoTokenizer
OUT=sys.argv[1] if len(sys.argv)>1 else 'out'
TOK=AutoTokenizer.from_pretrained(os.environ['BGE_M3_DIR']); ntok=lambda s:len(TOK(s,add_special_tokens=False)['input_ids']) if s else 0
L=lambda p:[json.loads(l) for l in open(p,encoding='utf-8')]
OLD=L('out/chunks_v6_256.jsonl'); C=copy.deepcopy(OLD); M={r['region_id']:r for r in L('out/map_filled_v8.jsonl')}
FINAL=f'{OUT}/chunks_v7_256.jsonl'; assert not os.path.exists(FINAL) and not os.path.exists(f'{OUT}/id_map_v7.csv'),FINAL
def one(pred):
    h=[c for c in C if pred(c)]; assert len(h)==1,[c['chunk_id'] for c in h]; return h[0]
def finish(c,head,body=None):
    c['embed_text']=head+'\n'+(body if body is not None else c['text'])+(('\n'+c['search_text']) if c['search_text'] else '')
    c['tokens']=ntok(c['text']); c['embed_tokens']=ntok(c['embed_text'])
path_of=lambda c:c['embed_text'].split('\n')[0]
# (1) p165 text panels: no text layer, no printed overall title; headings typed from the page image, body = OCR (search only)
PANELS={3247:['H: HYPOVOLEMIA OR HEMORRHAGE','H: HYPOXIA','H: HYPOTHERMIA','H: HYDROGEN ION (ACIDOSIS)','H: HYPER- OR HYPOKALEMIA, OTHER METABOLIC DISORDERS'],
        3248:['T: THROMBOSIS (PULMONARY EMBOLISM)','T: “TABLETS” (DRUG OVERDOSE)','T: CARDIAC TAMPONADE','T: CORONARY THROMBOSIS','T: TENSION PNEUMOTHORAX']}
for rid,heads in PANELS.items():
    c=one(lambda c:c['figure_id']==rid)
    ocr=open(f'out/chunk_v7_work/ocr_p165/{rid}.txt',encoding='utf-8').read()
    ocr=re.sub(r'\s+',' ',re.sub(r'(\w)-\n(\w)',r'\1\2',ocr)).strip()
    c['text']='\n'.join(heads); head=path_of(c); words=ocr.split(); lo,hi=0,len(words)
    while lo<hi:
        m=(lo+hi+1)//2
        if ntok(head+'\n'+c['text']+'\n'+' '.join(words[:m]))<=511: lo=m
        else: hi=m-1
    c['search_text']=' '.join(words[:lo]); c['image_path']=f'figures_v5/webp/{rid}.webp'; c['verified']='false'
    c['flags']=['figure_class:other','caption_transcribed_from_image','text_panel_in_image']+(['search_text_capped'] if lo<len(words) else [])
    finish(c,head)
# (2) merged Class / Level cell that runs over the page break: the letters are printed on the previous page (p410, p420), the colours continue
BLOCK=('| Paediatric antibiotic dosage and route','| Penicillin G |','| Amoxicillin |','| Ceftriaxone |','| Gentamicin^d |')
NOTE=' (merged: continued from the previous page)'
for tid in (8269,8423):
    c=one(lambda c:c['table_id']==tid and c['parts']['rows'] and c['parts']['rows'][0]==0)
    lines=c['text'].split('\n'); k=next(i for i,l in enumerate(lines) if l.startswith(BLOCK[0]))
    for n in range(5):
        l=lines[k+n]; assert l.startswith(BLOCK[n]) and l.endswith('|  |  |'),l
        lines[k+n]=l[:-len('|  |  |')]+(f'| I{NOTE} | B{NOTE} |' if n==0 else '| I | B |')
    old=c['embed_text']; head=path_of(c); c['text']='\n'.join(lines)
    c['flags']=c['flags']+['class_level_from_previous_page']; c['tokens']=ntok(c['text'])      # embed_text (compact, search only) unchanged
# (3) "Pediatric defibrillation" (region 3273) heads the paragraph below it, not the photo above it
f=one(lambda c:c['figure_id']==3271); h=M[3273]; title=h['text'].strip()
assert f['text'].split('\n')[-1]==title
f['text']='\n'.join(f['text'].split('\n')[:-1]); f['region_ids']=[x for x in f['region_ids'] if x!=3273]
entry=next(e for e in f['regions'] if e['region_id']==3273); f['regions']=[e for e in f['regions'] if e['region_id']!=3273]
f['flags']=[x for x in f['flags'] if not x.startswith('shown_text_from_children')]; finish(f,path_of(f))
t=one(lambda c:c['type']=='text' and any(e['region_id']==3274 and not e.get('overlap_only') for e in c['regions']))
para=' '.join(w[6] for w in t['words'] if w[0]==3274)[:40]; assert para in t['text']
t['text']=t['text'].replace(para,title+'\n'+para,1)
i=t['region_ids'].index(3274); t['region_ids'].insert(i,3273)
j=next(n for n,e in enumerate(t['regions']) if e['region_id']==3274); entry.pop('role',None); t['regions'].insert(j,entry)
k=next(n for n,w in enumerate(t['words']) if w[0]==3274); t['words'][k:k]=[[3273,*w[:5],w[5]] for w in h['words']]
finish(t,path_of(t))
# (4) chunks that are only a drawn arrow
for rid in (8583,8585):
    c=one(lambda c:c['figure_id']==rid); c['flags']=c['flags']+['decorative_no_content']
assert [c['chunk_id'] for c in C]==[c['chunk_id'] for c in OLD]
for c in C: c['pdf_pages']=sorted({e['page'] for e in c['regions']})
with open(FINAL,'w',encoding='utf-8') as fo:
    for c in C: fo.write(json.dumps(c,ensure_ascii=False,separators=(',',':'))+'\n')
rows=[]
for a,b in zip(OLD,C):
    d=[k for k in b if a.get(k)!=b[k]]
    rows.append((a['chunk_id'],b['chunk_id'],'unchanged' if not d else 'modified: '+', '.join(d)))
with open(f'{OUT}/id_map_v7.csv','w',newline='',encoding='utf-8') as fo:
    w=csv.writer(fo); w.writerow(['old_chunk_id','new_chunk_id','change']); w.writerows(rows)
for r in rows:
    if r[2]!='unchanged': print(r[0],r[2])
