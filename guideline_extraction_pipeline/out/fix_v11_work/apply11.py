"""Step 9 part 1: map_filled_v6.jsonl (+ tables_v7.jsonl, excluded_v2.csv) from map_filled_v5 / tables_v6 / figures_v2 / excluded.csv.
usage: apply11.py [outdir] (run from phase2/, senv). Refuses to overwrite in out/.
 a ocr_text of figures = figures_v2 (cleaned)   b order = integer rank per page   c printed_page of p11-13 = footer text (vii viii ix)
 d reference lists of sections 3 4 19 28 32 34 39 49 50 excluded (heading + following numbered items)   e 'Table N' mentions (refs) + caption link p315
 f excluded_v2.csv = excluded.csv in NFC + the new exclusions"""
import sys,os,json,csv,re,copy,unicodedata,collections
OUT=sys.argv[1] if len(sys.argv)>1 else 'out'; W='out/fix_v11_work'; LOG=W if OUT=='out' else OUT
FIN=[f'{OUT}/{k}' for k in ('map_filled_v6.jsonl','tables_v7.jsonl','excluded_v2.csv')]
if OUT=='out':
    for f in FIN: assert not os.path.exists(f),f
os.makedirs(OUT,exist_ok=True)
load=lambda p:[json.loads(l) for l in open(p,encoding='utf-8') if l.strip()]
M0=load('out/map_filled_v5.jsonl'); T0=load('out/tables_v6.jsonl'); F={r['region_id']:r for r in load('out/figures_v2.jsonl')}
M={r['region_id']:copy.deepcopy(r) for r in M0}; order0=[r['region_id'] for r in M0]
log=collections.defaultdict(list); nz=lambda s:re.sub(r'\s+',' ',s or '').strip()
# a
for rid,r in M.items():
    if r['type']=='picture' and 'ocr_text' in r and rid in F and F[rid].get('ocr_text')!=r['ocr_text']:
        log['ocr'].append((rid,len(r['ocr_text'] or ''),len(F[rid]['ocr_text'] or ''))); r['ocr_text']=F[rid]['ocr_text']
# b
byp=collections.defaultdict(list)
for i,rid in enumerate(order0): byp[M[rid]['page']].append((M[rid]['order'],i,rid))
nfl=0
for p,L in byp.items():
    for k,(o,i,rid) in enumerate(sorted(L)):
        if M[rid]['order']!=k: log['order'].append((rid,p,M[rid]['order'],k))
        if isinstance(M[rid]['order'],float) and M[rid]['order']!=k: nfl+=1
        M[rid]['order']=k
# c
for p in (11,12,13):
    ft=[r for r in M.values() if r['page']==p and r['type']=='page_footer'][0]['text'].strip()
    for r in M.values():
        if r['page']==p: r['printed_page']=ft; log['printed'].append((r['region_id'],p,ft))
# d
SECS={3,4,19,28,32,34,39,49,50}; HEAD=re.compile(r'^[IVXL]+[\s.\-]*R?E?F?E?R+E?N?C?E?S?$|^[IVXL]+[\s.\-]*(RE)?FERENCES$',re.I)
HEAD=re.compile(r'^[IVXL]+\s*[.\-]?\s*(R?E?FER+ENCES|REFERECES)\s*$',re.I)
live=sorted([r for r in M.values() if not r['excluded']],key=lambda r:(r['page'],r['order']))
for sn in SECS:
    seq=[r for r in live if str(r.get('section_number'))==str(sn)]
    h=[k for k,r in enumerate(seq) if r['type']=='section_header' and HEAD.match(nz(r['text']))]
    assert len(h)==1,(sn,h)
    for r in seq[h[0]:]:
        if r['type'] in('table','picture'): break
        assert r['type'] in('section_header','list_item','text'),(sn,r['region_id'],r['type'])
        r['excluded']=True; r['exclude_reason']='reference list'; log['refs'].append((sn,r['page'],r['region_id'],r['type'],nz(r['text'])[:90]))
# e
MENT={6343:('Table 1',1),7958:('Table 3',3),2307:('Table 6',6),8636:('table 2',2)}
def fixref(rid,idx,status,targets,note):
    if not M[rid].get('refs'): M[rid]['refs']=[dict(mention=MENT[rid][0],label='table',number=MENT[rid][1],status='unresolved',targets=[])]
    x=M[rid]['refs'][idx]; x['status']=status; x['targets']=targets; x['note_v6']=note
fixref(6343,0,'resolved',[6344],'table of causes directly below; its caption is the line 6345 "Table 1: ..."')
M[6345]['used_as_caption']=True; M[6345]['caption_for']=[6344]
M[6344]['caption_region_ids']=[6345]; M[6344]['caption_text']=M[6345]['text']
log['table_mentions'].append((6343,'resolved -> table 6344 (caption 6345 linked)'))
fixref(7958,0,'resolved',[7959],'"Management of VKA overdose and bleeding" = the INR table 7959 below (the printed table has no number)')
log['table_mentions'].append((7958,'resolved -> table 7959 (content match; label "Table 3" is not printed on it)'))
for rid,why in((2307,'no "Table 6" exists in the document; the tables on p115-116 are Table-4 and Table-5 (Table-5 "Indication of extracorporeal support" is probable) - not guessed'),
                (8636,'"(table 2)" after "NYHA functional class III or IV": the document has no NYHA table on p434-438 (the only table nearby is the colchicine drug table 8630, p435) - not resolvable')):
    fixref(rid,0,'unresolved',[],'unresolved: '+why); log['table_mentions'].append((rid,'unresolved: '+why))
# assert Rule A/B
A=['page','l','t','r','b','region_id','docling_ref','parent_id','caption_of','continues_from']
for rid,r in M.items():
    o=[x for x in M0 if x['region_id']==rid][0] if False else None
O={r['region_id']:r for r in M0}
for rid,r in M.items():
    for k in A: assert r.get(k)==O[rid].get(k),(rid,k)
    assert set(O[rid])<=set(r)
for k in ('parent_id','caption_of','continues_from','docling_ref'): assert sum(r.get(k) is not None for r in M.values())==sum(r.get(k) is not None for r in O.values())
assert len(M)==len(O) and all(isinstance(r['order'],int) for r in M.values())
def dump(path,rows):
    with open(path,'w',encoding='utf-8') as f:
        for r in rows: f.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
dump(FIN[0],[M[i] for i in order0])
# tables v7
T=[]
for t in T0:
    t=copy.deepcopy(t); rid=t['region_id']
    if rid in M: t['order']=M[rid]['order']
    if rid==6344: t['captions_added']=(t.get('captions_added') or [])+[6345]
    T.append(t)
dump(FIN[1],T)
# excluded_v2.csv
rows=list(csv.DictReader(open('out/excluded.csv',encoding='utf-8')))
for r in rows:
    for k in r: r[k]=unicodedata.normalize('NFC',r[k])
for rid,r in M.items():
    if r['excluded'] and not O[rid]['excluded']: rows.append(dict(page=r['page'],region_id=rid,type=r['type'],reason=r['exclude_reason'],text=unicodedata.normalize('NFC',r['text'] or '')))
with open(FIN[2],'w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=['page','region_id','type','reason','text']); w.writeheader(); w.writerows(rows)
json.dump({k:v for k,v in log.items()},open(f'{LOG}/changes11.json','w'),ensure_ascii=False,indent=1,default=str)
print({k:len(v) for k,v in log.items()},'order floats fixed',nfl)
