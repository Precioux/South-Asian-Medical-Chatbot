"""Step 15: chunks_v9 = chunks_v8 + (1) a title line on every table chunk, (2) interpretation lines / band tables repeated with their score table, (3) table 9275 parts 1 of 2 / 2 of 2.
Titles and notes were chosen by eye from the page images; text comes from the map (region ids) except where typed from a picture.  Ids and order kept.  Run from phase2/, senv, env BGE_M3_DIR.
usage: make_v9.py [outdir]  (default out; refuses to overwrite).  Writes chunks_v9_256.jsonl, id_map_v9.csv, titles_notes.md."""
import sys,os,json,re,csv,copy
os.environ.setdefault('USE_TF','0'); os.environ.pop('HF_TOKEN',None)
from transformers import AutoTokenizer
OUT=sys.argv[1] if len(sys.argv)>1 else 'out'
TOK=AutoTokenizer.from_pretrained(os.environ['BGE_M3_DIR']); ntok=lambda s:len(TOK(s,add_special_tokens=False)['input_ids']) if s else 0
OLD=[json.loads(l) for l in open('out/chunks_v8_256.jsonl',encoding='utf-8')]; C=copy.deepcopy(OLD)
M={r['region_id']:r for r in map(json.loads,open('out/map_filled_v8.jsonl',encoding='utf-8'))}
F=[f'{OUT}/chunks_v9_256.jsonl',f'{OUT}/id_map_v9.csv',(f'{OUT}/chunk_v9_work/titles_notes.md' if OUT=='out' else f'{OUT}/titles_notes.md')]; assert not any(map(os.path.exists,F)),F
def T(rid):     # printed text of a region without its list marker
    return re.sub(r'^[•▪●■❖➢☛o\-–]\s+','',re.sub(r'\s+',' ',M[rid]['text']).strip()).replace('^*','*')
def R(*ids): return [(T(i),i) for i in ids]
def X(text,*ids): return [(text,ids[0] if ids else None)]+[(None,i) for i in ids[1:]]
q=T(5040); cut=q.index('The qSOFA score is'); QT,QN=q[:cut].strip(),q[cut:]
CURB=[r['region_id'] for r in sorted(M.values(),key=lambda r:r['t']) if r['page']==261 and re.search(r'Score [0245] – [135]:',r.get('text') or '')]; assert len(CURB)==3
ACS=R(6037,6038)
# table_id: (title lines, continued)
TITLE={798:(R(793,796),False), 866:(R(next(i for i,r in M.items() if r['page']==33 and (r.get('text') or '').strip()=='Oxygen cylinders')),False),
 867:(X('Cylinder size'),False),
 1072:(R(1069),True), 1147:(X('Sequential Organ Failure Assessment (SOFA)',1144),True), 1222:(R(1218,1219),True),
 1882:([(T(1880),1880),(T(1881)[T(1881).index('The study also found'):],1881)],False), 1959:(R(1953),True),
 3155:(R(3153),False), 3157:(R(3153),True), 3164:(R(3162),False), 5041:([(QT,5040)],False),
 5169:(R(next(i for i,r in M.items() if r['page']==257 and 'CASE DEFINITION' in (r.get('text') or ''))),False), 5283:(R(5281),False),
 5392:(R(5388),False), 5501:(R(5500),False), 5837:(R(5836),False), 9385:(R(5836),False), 6027:(R(6025),False), 6032:(R(6031),False), 9387:(R(6031),False),
 6041:(ACS,False), 6043:(ACS,True), 6049:(R(6044),False), 9388:(R(6044),False), 9389:(R(6044),False), 9390:(R(6044),False),
 6051:(X('Table 3 Antiplatelet agents in non–ST-elevation myocardial infarction'),False),
 6450:(R(6446,6448),False), 6459:(R(6446),True),
 6650:(R(6647),False), 6651:(R(6647),False), 7127:(R(7093),False), 7129:(R(7093),True), 7668:(X('Carpentier’s Classification'),False),
 8117:(R(8115),False), 8167:(R(8164),False), 8168:(R(8164),False), 8322:(R(8319),False), 8323:(R(8319),False),
 8262:(R(8260),False), 8416:(R(8414),False), 8297:(R(8295),False), 8449:(R(8447),False), 8420:(R(8419),False), 8517:(R(8513),False),
 9275:(R(9272),True), 9277:(R(9272),True), 9279:(R(9272),True), 9290:(R(9288),False),
 9381:(R(6192),False), 9391:(R(next(i for i,r in M.items() if r['page']==324 and 'Annex 1' in (r.get('text') or ''))),False),
 9392:(R(next(i for i,r in M.items() if r['page']==325 and 'Annex 2' in (r.get('text') or ''))),False),
 9393:(R(next(i for i,r in M.items() if r['page']==402 and 'Annex 1' in (r.get('text') or ''))),False),
 9395:(R(6012),True)}
TITLE[9394]=TITLE[9393]
# corrections after test v11
h=lambda i:M[i]['text'].lstrip('• ').strip()
TITLE[1959]=([(h(1953),1953),(T(1954).split('. Prompt')[0]+'.',1954)],False)
TITLE[1147]=(TITLE[1147][0],False)
v=T(6455); TITLE[6459]=([(v.split('. VKA are')[0]+'.',6455)],False)
TITLE[7127]=(R(7102),False); TITLE[7129]=(R(7102),True)
TITLE[6344]=([(T(6343).split('. The primary')[0]+'.',6343)],False)
TITLE[8144]=(R(8136),False); TITLE[8150]=(R(8145),False)
TITLE[9381]=([(T(6192),6192),(h(6195),6195)],False)
TITLE[6650]=(R(6645,6647),False); TITLE[6651]=(R(6645,6647),False)
TITLE[1068]=(R(1065),False); TITLE[1070]=(R(1065),False); TITLE[1074]=(R(1065),False); TITLE[1072]=([(T(1065),1065),(T(1069),1069)],True)
# table_id: note lines printed under / next to it
NOTES={965:R(966,967), 974:R(975,976,977,978), 1730:R(1731), 3797:None, 5041:[(QN,5040),(T(5042),5042)], 5283:R(*CURB), 5392:R(5390,5391),
       6034:R(6035,6036), 5039:R(5037), 5598:R(5602), 9381:R(6205), 7940:R(7941,7942,7943,7944,7945), 8117:R(8118,8119,8120)}
GCS='Mild TBI: GCS of 13-15, Moderate TBI: GCS of 9-12 and Severe TBI: GCS of 3-8'
g=next(c for c in OLD if c['table_id']==3799); assert GCS in g['text']
NOTES[3797]=[(GCS,3799)]
# score table <- band / meaning table repeated below it
BANDS={965:[971],1145:[1147],5837:[9385],6026:[6027],6030:[9386],6496:[9391],6499:[9392],8084:[9393,9394],8104:[8107],8110:[8112]}
def entry(i,role):
    r=M[i]; return {'region_id':i,'page':r['page'],'box':[r['l'],r['t'],r['r'],r['b']],'type':r['type'],'role':role}
def add_regions(c,ids,role,front):
    new=[i for i in ids if i is not None and i not in c['region_ids']]
    new=list(dict.fromkeys(new))
    E=[entry(i,role) for i in new]
    c['region_ids']=new+c['region_ids'] if front else c['region_ids']+new
    c['regions']=E+c['regions'] if front else c['regions']+E
def pipes(tid):
    out=[]
    for c in OLD:
        if c['table_id']==tid: out.append('\n'.join(l for l in c['text'].split('\n') if l.startswith('|')))
    assert len(out)==1,(tid,len(out)); return out[0]
LOG={'title':[],'note':[],'band':[]}
for c in C:
    t=c['table_id']
    if c['type']!='table': continue
    path,body=c['embed_text'].split('\n',1)
    srch=c['search_text']
    if srch: assert body.endswith('\n'+srch) or body==srch,c['chunk_id']; body=body[:-len(srch)].rstrip('\n')
    top=[]; below=[]; flags=[]
    if t in TITLE:
        lines,cont=TITLE[t]
        top=[x for x,_ in lines if x]
        if cont: top[-1]+=' (continued)'
        add_regions(c,[i for _,i in lines],'title',True); flags.append('title_added')
        if any(i is None for _,i in lines): flags.append('title_or_note_transcribed_from_image')
        LOG['title'].append((c['chunk_id'],t,' / '.join(top)))
    if t in NOTES and (t!=5598 or any('*' in l for l in c['text'].split('\n') if l.startswith('|'))):   # footnote only where its asterisk is
        below+=[x for x,_ in NOTES[t] if x and x not in c['text']]
        add_regions(c,[i for _,i in NOTES[t]],'note',False)
        if below: flags.append('interpretation_added'); LOG['note'].append((c['chunk_id'],t,' | '.join(below)))
    for b in BANDS.get(t,[]):
        below+=['',pipes(b)]
        add_regions(c,[b],'repeated_table',False); flags.append(f'band_table_repeated:{b}'); LOG['band'].append((c['chunk_id'],t,b))
    if top:
        c['text']='\n'.join(f'**{x}**' for x in top)+'\n\n'+c['text']; body='\n'.join(top)+'\n'+body
    if below:
        add='\n'.join(below).strip('\n'); c['text']+='\n\n'+add
    if top or below:
        make=lambda extra:path+'\n'+body+(('\n'+extra) if extra else '')+(('\n'+srch) if srch else '')
        extra='\n'.join(below).strip('\n') if below else ''
        c['embed_text']=make(extra)
        if below and ntok(c['embed_text'])>510:      # shown text keeps everything; search text keeps whole lines as far as they fit
            keep=extra.split('\n')
            while keep and ntok(make('\n'.join(keep)))>510: keep.pop()
            c['embed_text']=make('\n'.join(keep)); flags.append('notes_cut_in_embed_text')
        c['flags']=c['flags']+flags; c['tokens']=ntok(c['text']); c['embed_tokens']=ntok(c['embed_text'])
        # pages: the table's own pages stay first; only later pages of added regions are appended
        later=sorted({e['page'] for e in c['regions'] if e['page']>max(c['pdf_pages'])})
        c['printed_pages']=c['printed_pages']+[type(c['printed_pages'][0])(p-13) for p in later]
        c['pdf_pages']=c['pdf_pages']+later
# p34 cylinder drawing: the letters and dimensions are printed under its columns (typed from the page image)
c=next(c for c in C if c['table_id']==866)
a='|  |  |  |  |  |  |\n| --- | --- | --- | --- | --- | --- |'; b='|  | D | E | F | G | J |\n| --- | --- | --- | --- | --- | --- |'
dim='| Dimensions: height × diameter (mm) | 535 × 102 | 865 × 102 | 930 × 140 | 1320 × 178 | 1520 × 229 |'
assert c['text'].count(a)==1 and c['text'].count('\n\nNote: dimensions')==1
c['text']=c['text'].replace(a,b).replace('\n\nNote: dimensions','\n'+dim+'\n\nNote: dimensions')
path=c['embed_text'].split('\n')[0]; c['embed_text']=path+'\n'+c['text'].replace('**','')
c['flags']=c['flags']+['cylinder_letters_and_dimensions_from_image']; c['tokens']=ntok(c['text']); c['embed_tokens']=ntok(c['embed_text'])
# (3) image-only table in two chunks
two=[c for c in C if c['table_id']==9275]; assert len(two)==2
for n,c in enumerate(two,1): c['parts']=dict(c['parts'],part=n,of=2)
# the title takes room in table 9275's two chunks: move whole cells from the first to the second, nothing is dropped
full='; '.join(c['search_text'] for c in two)
head=[c['embed_text'][:-len(c['search_text'])-1] for c in two]
cells=two[0]['search_text'].split('; '); rest=two[1]['search_text'].split('; ')
while ntok(head[0]+'\n'+'; '.join(cells))>510: rest.insert(0,cells.pop())
for c,h,part in zip(two,head,(cells,rest)):
    c['search_text']='; '.join(part); c['embed_text']=h+'\n'+c['search_text']; c['embed_tokens']=ntok(c['embed_text'])
assert '; '.join(c['search_text'] for c in two)==full
over=[c['chunk_id'] for c in C if c['embed_tokens']>510]; assert not over,over
untitled=[c['chunk_id'] for c in C if c['type']=='table' and (c['text'].startswith('|') or c['text'].startswith('See the table image'))]; assert not untitled,untitled
assert [c['chunk_id'] for c in C]==[c['chunk_id'] for c in OLD]
with open(F[0],'w',encoding='utf-8') as f:
    for c in C: f.write(json.dumps(c,ensure_ascii=False,separators=(',',':'))+'\n')
with open(F[1],'w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['old_chunk_id','new_chunk_id','change'])
    for a,b in zip(OLD,C):
        d=[k for k in b if a.get(k)!=b[k]]; w.writerow((a['chunk_id'],b['chunk_id'],'unchanged' if not d else 'modified: '+', '.join(d)))
with open(F[2],'w',encoding='utf-8') as f:
    f.write('# Step 15: what was added\n\n## Title lines\n| chunk | table | title |\n|---|---|---|\n')
    for x in LOG['title']: f.write('| %s | %s | %s |\n'%(x[0],x[1],x[2].replace('|','/')))
    f.write('\n## Interpretation lines added below the table\n| chunk | table | lines |\n|---|---|---|\n')
    for x in LOG['note']: f.write('| %s | %s | %s |\n'%(x[0],x[1],x[2].replace('|','/')))
    f.write('\n## Band / meaning tables repeated below the score table\n| chunk | score table | repeated table |\n|---|---|---|\n')
    for x in LOG['band']: f.write('| %s | %s | %s |\n'%x)
print({k:len(v) for k,v in LOG.items()},'embed max',max(c['embed_tokens'] for c in C),'text>384',sum(c['tokens']>384 for c in C),max(c['tokens'] for c in C))
print('cut in embed',[c['chunk_id'] for c in C if 'notes_cut_in_embed_text' in c['flags']])
