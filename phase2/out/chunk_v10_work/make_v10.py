"""Step 16: chunks_v10 = chunks_v9 + FDA category definitions (full text of table 9261, p464) on the pregnancy drug table chunks, the mWHO condition lists (p446-447) on the mWHO table chunk,
and errata E39 (overlapping Wells bands, p324).  Ids and order kept.  Run from phase2/, senv, env BGE_M3_DIR.   usage: make_v10.py [outdir]  (default out; refuses to overwrite)"""
import sys,os,json,re,csv,io,copy
os.environ.setdefault('USE_TF','0'); os.environ.pop('HF_TOKEN',None)
from transformers import AutoTokenizer
OUT=sys.argv[1] if len(sys.argv)>1 else 'out'
TOK=AutoTokenizer.from_pretrained(os.environ['BGE_M3_DIR']); ntok=lambda s:len(TOK(s,add_special_tokens=False)['input_ids'])
OLD=[json.loads(l) for l in open('out/chunks_v9_256.jsonl',encoding='utf-8')]; C=copy.deepcopy(OLD)
M={r['region_id']:r for r in map(json.loads,open('out/map_filled_v8.jsonl',encoding='utf-8'))}
F=[f'{OUT}/chunks_v10_256.jsonl',f'{OUT}/id_map_v10.csv',f'{OUT}/guideline_errata_v5.csv']; assert not any(map(os.path.exists,F)),F
def entry(i,role):
    r=M[i]; return {'region_id':i,'page':r['page'],'box':[r['l'],r['t'],r['r'],r['b']],'type':r['type'],'role':role}
def add(c,ids,role):
    for i in ids:
        if i not in c['region_ids']: c['region_ids'].append(i); c['regions'].append(entry(i,role))
# ---- FDA definitions: every excerpt between the "…" marks must be printed in the table cell
cells={}
for x in M[9261]['cells']:
    t=re.sub(r'\s+',' ',x['text']).strip()
    if t.startswith('Rating'): key=t
    else: cells[key]=t
assert len(cells)==5
# full definitions: every shortened form tried changed the meaning of a rating (test v12)
CAUTION=re.sub(r'\s+',' ',M[9259]['text']).strip(); assert CAUTION.endswith('no longer recommended.')
FDA='\n'.join(['Table 1. FDA Drug Classifications (printed page 451)']+[f'{k}: {cells[k]}' for k in sorted(cells,key=lambda k:'ABCDX'.index(k[-1]))]+[CAUTION])
n_fda=0
for c in C:
    if c['table_id'] in (9273,9275,9277,9279):
        c['text']+='\n\n'+FDA; add(c,[9260,9261,9259],'note'); c['flags']=c['flags']+['fda_definitions_added']; c['tokens']=ntok(c['text']); n_fda+=1
# ---- mWHO condition lists
ids=[i for i in range(8858,8894) if i in M and M[i]['type'] in ('section_header','list_item') and not M[i]['excluded']]
assert M[ids[0]]['text']=='mWHO I' and M[ids[-1]]['text'].startswith('⇨ Advised against')
lines=[re.sub(r'\s+',' ',M[i]['text']).strip() for i in ids]
w=[c for c in C if c['table_id']==8857]; assert len(w)==1; w=w[0]
assert not w['search_text']
w['text']+='\n\n'+'\n'.join(('\n' if l.startswith('mWHO') and k else '')+l for k,l in enumerate(lines))
add(w,ids,'note'); keep=list(lines); base=w['embed_text']
while ntok(base+'\n'+'\n'.join(keep))>510: keep.pop()
w['embed_text']=base+'\n'+'\n'.join(keep)
w['flags']=w['flags']+['condition_lists_added']+(['notes_cut_in_embed_text'] if len(keep)<len(lines) else [])
w['tokens']=ntok(w['text']); w['embed_tokens']=ntok(w['embed_text'])
w['pdf_pages']=[446,447]; w['printed_pages']=[type(w['printed_pages'][0])(p-13) for p in w['pdf_pages']]
# ---- p333: no caption separates the two tables; their own header words name them
for tid,name in ((6650,'Thresholds for diagnosing HTN based on clinic and out-of-clinic BP'),(6651,'Classification')):
    c=next(c for c in C if c['table_id']==tid); old='**HYPERTENSION**\n**I. DEFINITION**\n'
    assert c['text'].startswith(old) and c['embed_text'].count('HYPERTENSION\nI. DEFINITION\n')==1
    c['text']='**HYPERTENSION**\n**'+name+'**\n'+c['text'][len(old):]
    c['embed_text']=c['embed_text'].replace('HYPERTENSION\nI. DEFINITION\n','HYPERTENSION\n'+name+'\n')
    c['regions']=[e for e in c['regions'] if e['region_id']!=6647]; c['region_ids']=[i for i in c['region_ids'] if i!=6647]
    c['tokens']=ntok(c['text']); c['embed_tokens']=ntok(c['embed_text'])
assert all(any(6647 in c['region_ids'] for c in C) for _ in [0])
# ---- `partial` on title / note regions of which only a part is shown
norm=lambda t:re.sub(r'[\s*]','',re.sub(r'^[•▪●■❖➢☛o\-–]\s+','',t.strip()).replace('^*','*'))
PARTIAL=[]
for c in C:
    if c['type']!='table': continue
    shown=norm(c['text'].replace('(continued)',''))
    for e in c['regions']:
        r=M[e['region_id']]
        if e.get('role') in ('title','note') and r['type'] not in ('table','picture') and r.get('text') and norm(r['text']) not in shown and not e.get('partial'):
            if e['region_id']==5040: continue      # shown whole: first sentence as title, the rest below the rows
            e['partial']=True; PARTIAL.append((c['chunk_id'],e['region_id']))
print('partial',PARTIAL)
# ---- errata E39
raw=open('out/guideline_errata_v4.csv','rb').read(); assert raw.endswith(b'\r\n') and len(list(csv.reader(io.StringIO(raw.decode('utf-8')))))==39
b=io.StringIO()
csv.writer(b,lineterminator='\r\n').writerow(['324','311','table 6496 + table 9391, Wells probability bands for pulmonary embolism','Intermediate 2 - 6; High ≥ 6','a score of 6 falls in both bands','yes','needs clinician'])
n_w=0
for c in C:
    if c['table_id'] in (6496,9391): c['errata_ids']=c['errata_ids']+['E39']; n_w+=1
assert n_w==2 and n_fda==11
assert [c['chunk_id'] for c in C]==[c['chunk_id'] for c in OLD] and max(c['embed_tokens'] for c in C)<=510
open(F[2],'wb').write(raw+b.getvalue().encode('utf-8'))
with open(F[0],'w',encoding='utf-8') as f:
    for c in C: f.write(json.dumps(c,ensure_ascii=False,separators=(',',':'))+'\n')
with open(F[1],'w',newline='',encoding='utf-8') as f:
    wr=csv.writer(f); wr.writerow(['old_chunk_id','new_chunk_id','change'])
    for a,c in zip(OLD,C):
        d=[k for k in c if a.get(k)!=c[k]]; wr.writerow((a['chunk_id'],c['chunk_id'],'unchanged' if not d else 'modified: '+', '.join(d)))
tb=[c['tokens'] for c in C if c['type']=='table' and c['tokens']>384]
print('changed',sum(a!=c for a,c in zip(OLD,C)),'| table >384',len(tb),'max',max(tb),'| mWHO',w['tokens'],w['embed_tokens'],f'{len(keep)}/{len(lines)} lines in embed')
