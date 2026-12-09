"""Part 1 outputs (read only): every string on p333/p335 that states the four >= thresholds as strictly greater."""
import json,re,csv,collections
O='../out/'
TH={333:['180','110','140'],335:['4']}
PRE=r'(?:greater than|more than|higher than|above|over|exceed(?:s|ing)?|lớn hơn|cao hơn|trên|ខ្ពស់ជាង|លើសពី|ច្រើនជាង|ធំជាង|ສູງກວ່າ|ຫຼາຍກວ່າ|ເກີນ)'
def hits(s,p):
    for n in TH[p]:
        for m in re.finditer(rf'(?<![≥=])>\s*{n}(?![\d.])',s): yield n,'symbol >',m
        for m in re.finditer(rf'{PRE}\s*{n}(?![\d.])',s,re.I):
            if n=='4' and not re.search(r'CKD|grade|độ',s[max(0,m.start()-40):m.end()],re.I): continue
            yield n,'words "greater than"',m
def walk(o,path=''):
    if isinstance(o,str): yield path,o
    elif isinstance(o,dict):
        for k,v in o.items(): yield from walk(v,f'{path}.{k}' if path else k)
    elif isinstance(o,list):
        for i,v in enumerate(o): yield from walk(v,f'{path}[{i}]')
PAGES={}
rows=[]; scanned=collections.Counter()
def add(f,kind,ident,p,rec):
    scanned[f]+=1
    for path,s in walk(rec):
        for n,how,m in hits(s,p):
            lang=next((l for l in('km','lo','vi') if re.search(rf'(\.|_){l}(\b|\[|\.|$)',path)),'en')
            where='evidence quote' if 'evidence' in path else ('question' if re.search('question|paraphrase',path) else ('answer' if 'answer' in path else 'chunk text / metadata'))
            rows.append([f,kind,ident,p,path,lang,where,('≥' if n!='4' else '≥')+n,how,s[max(0,m.start()-50):m.end()+20].replace('\n',' ')])
for f in ['pipeline/stage4_chunk/chunks_256.jsonl','pipeline/stage4_chunk/chunks_512.jsonl','pipeline/stage4_chunk/excluded.jsonl','offline/chunks_256.translated.jsonl',
          'unified_output.jsonl','pipeline/stage2_extract/unified_output.jsonl','pipeline/stage3_verify/unified_output.verified.jsonl']:
    for l in open(O+f):
        c=json.loads(l); pages=c.get('pages') or [c.get('page')]
        ident=c.get('chunk_id') or c.get('id')
        if f.endswith('chunks_256.jsonl'): PAGES[ident]=pages
        for p in TH:
            if p in pages: add(f,'chunk' if 'chunk_id' in c else 'block',ident,p,c)
for f in ['offline/qa_bank.jsonl','offline/qa_bank.clean.jsonl','offline/qa_bank.expanded.jsonl']:
    for l in open(O+f):
        d=json.loads(l)
        for p in TH:
            if p in PAGES.get(d['chunk_id'],[]): add(f,'qa',d['qa_id'],p,d)
with open('out/part1_threshold_errors.csv','w',newline='',encoding='utf-8') as fh:
    w=csv.writer(fh); w.writerow(['file (under ml/out/)','kind','id','pdf_page','field','language','where','printed_threshold','stored_as','context']); w.writerows(rows)
print('records scanned',dict(scanned))
g=collections.defaultdict(set)
for r in rows: g[(r[0],r[2])].add((r[7],r[6],r[5]))
print('rows',len(rows),'distinct (file,id)',len(g))
for k,v in g.items(): print(k,sorted({x[0] for x in v}),sorted({x[1] for x in v}),sorted({x[2] for x in v}))
