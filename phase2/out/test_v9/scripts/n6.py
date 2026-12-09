import json,csv,os,hashlib,collections,re,unicodedata
from PIL import Image
L=lambda p:[json.loads(l) for l in open(p,encoding='utf-8')]
A={c['chunk_id']:c for c in L('out/chunks_v6_256.jsonl')};B=L('out/chunks_v7_256.jsonl')
rows=list(csv.DictReader(open('out/id_map_v7.csv')))
bad=[]
for r,c in zip(rows,B):
    d={k for k in c if A[r['old_chunk_id']].get(k)!=c[k]}
    s=set(r['change'].split(': ')[1].split(', ')) if ':' in r['change'] else set()
    if d!=s or r['new_chunk_id']!=c['chunk_id']: bad.append((r,d))
print('id_map rows',len(rows),'mismatch',bad)
R='out/handoff_part2'
files=sorted(os.path.relpath(os.path.join(d,f),R) for d,_,fs in os.walk(R) for f in fs)
man=list(csv.DictReader(open(R+'/MANIFEST.csv')))
mp={m['path'] for m in man}
print('files',len(files),'manifest rows',len(man),'unlisted',set(files)-mp,'missing',mp-set(files))
print('hash/size wrong',[m['path'] for m in man if hashlib.sha256(open(f"{R}/{m['path']}",'rb').read()).hexdigest()!=m['sha256'] or os.path.getsize(f"{R}/{m['path']}")!=int(m['bytes'])])
same=lambda a,b:open(a,'rb').read()==open(b,'rb').read()
print('chunks==out',same(R+'/chunks_v7_256.jsonl','out/chunks_v7_256.jsonl'),'errata==v3',same(R+'/guideline_errata.csv','out/guideline_errata_v3.csv'),'README==work',same(R+'/README.md','out/chunk_v7_work/handoff_README.md'))
H=L(R+'/chunks_v7_256.jsonl')
imgs=[c['image_path'] for c in H if c['image_path']]
fail=[]
for p in set(imgs):
    try:
        im=Image.open(f'{R}/{p}'); im.load()
        if im.size[0]<5: fail.append(p)
        if not same(f'{R}/{p}',f'out/{p}'): fail.append(('differs',p))
    except Exception as e: fail.append((p,str(e)))
inimg={f for f in files if f.endswith(('.webp','.png'))}
print('chunks with image',len(imgs),'distinct',len(set(imgs)),'fail',fail,'unused images',inimg-set(imgs))
print('size MB',sum(os.path.getsize(f'{R}/{f}') for f in files)/1e6)
print(collections.Counter(c['type'] for c in H),'verified',collections.Counter(c['verified'] for c in H))
E=list(csv.DictReader(open(R+'/guideline_errata.csv',encoding='utf-8')));print('errata rows',len(E),'cols',list(E[0]),'bad ids',[x for c in H for x in c['errata_ids'] if not 1<=int(x[1:])<=len(E)],'chunks with errata',sum(bool(c['errata_ids']) for c in H))
from transformers import AutoTokenizer
t=AutoTokenizer.from_pretrained(os.environ['BGE_M3_DIR']);nt=lambda s:len(t(s,add_special_tokens=False)['input_ids'])
over=[(nt(c['text']),c['chunk_id'],c['type']) for c in H if nt(c['text'])>384];print('text>384',len(over),'table',sum(o[2]=='table' for o in over),max(over),'embed max',max(nt(c['embed_text']) for c in H))
print('show_image_only',[(c['chunk_id'],c['table_id'],c['image_path']) for c in H if c['show_image_only']])
print('image_path non-null on non figure/non image-only',[c['chunk_id'] for c in H if c['image_path'] and not(c['type']=='figure' or c['show_image_only'])])
fig=[c for c in H if c['type']=='figure']
print('figure no image',[(c['chunk_id'],c['text'],c['flags']) for c in fig if not c['image_path']])
gen=[c for c in fig if re.match(r'Figure in section \d+ \(.*\), page \d+',c['text'])]
print('generic caption: exact whole text',sum(bool(re.fullmatch(r'Figure in section \d+ \(.*\), page \d+',c['text'])) for c in gen),'starting with',len(gen),'anywhere',sum(bool(re.search(r'Figure in section \d+',c['text'])) for c in fig),'flag',sum('generic_caption' in c['flags'] for c in fig))
print('text chunk with words missing',sum(1 for c in H if c['type']=='text' and not c.get('words')),'words on non-text',sum(1 for c in H if c['type']!='text' and c.get('words')))
two=[(c['chunk_id'],c['pdf_pages']) for c in fig if len(c['pdf_pages'])>1];print('2-page figure chunks',two)
print('merge note forms',collections.Counter(re.sub(r'"[^"]*"','"_"',re.sub(r'\d+','N',m)) for c in H for m in re.findall(r'\(merged: ([^()]*(?:\([^()]*\)[^()]*)*)\)',c['text'])).most_common())
print('pdf-13',[(c['chunk_id'],c['pdf_pages'],c['printed_pages']) for c in H if [ {11:'vii',12:'viii',13:'ix'}.get(p,p-13) for p in c['pdf_pages']]!=c['printed_pages']][:5])
print('same ids v5',[json.loads(l)['chunk_id'] for l in open('out/chunks_v5_256.jsonl')]==[c['chunk_id'] for c in H])
print('fields not in README:',sorted(set(k for c in H for k in c)))
print('flags',collections.Counter(f.split(':')[0] for c in H for f in c['flags']))
print('regions keys',collections.Counter(k for c in H for e in c['regions'] for k in e), collections.Counter(e.get('role') for c in H for e in c['regions']))
print('parts keys',collections.Counter(k for c in H if c.get('parts') for k in c['parts']))
# merged written once in embed_text; 'at most 512'
for p in (157,297,354):
    print(p,[(c['chunk_id'],c['table_id'],c['text'].split('\n')[0][:70]) for c in H if c['type']=='table' and p in c['pdf_pages']])
for k in ('s04_shock_0025','s46_infectious_endocarditis_0043','s48_constrictive_pericarditis_0002','s48_constrictive_pericarditis_0004','s41_mitral_stenosis_ms_0005'):
    c=next(c for c in H if c['chunk_id']==k); print(k,c['type'],c['image_path'],c['flags'],repr(c['text'][:300]),c['tokens'])
print('Ons et',[c['chunk_id'] for c in H if 'Ons et of actio' in c['text']])
print('alteplase/bicarb in 0033/34 text/search',[(c['chunk_id'],'alteplase' in c['text'],'alteplase' in c['search_text'],'bicarbonate' in c['search_text']) for c in H if c['chunk_id'].endswith(('basic_0033','basic_0034'))])
