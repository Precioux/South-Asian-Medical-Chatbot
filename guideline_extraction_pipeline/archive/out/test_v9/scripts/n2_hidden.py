"""words of the PDF text layer that are in no chunk TEXT (as a token on that page) and lie outside every shown image (figure image box / image-only table box)."""
import json,collections,re,unicodedata,pymupdf
M=list(map(json.loads,open('out/map_filled_v8.jsonl')));R={r['region_id']:r for r in M}
C=list(map(json.loads,open('out/chunks_v7_256.jsonl')))
doc=pymupdf.open('../data/source.pdf')
nz=lambda s:re.sub(r'[^0-9a-z<>≤≥=%+]','',unicodedata.normalize('NFKC',s or '').lower())
txt=collections.defaultdict(str);img=collections.defaultdict(list)
for c in C:
    for p in {g['page'] for g in c['regions']}: txt[p]+=' '+nz(c['text'].replace('^','').replace('_',''))
    if c['image_path']:
        i=c['figure_id'] if c['figure_id'] is not None else c['table_id']; r=R[i]
        img[r['page']].append((r['l'],r['t'],r['r'],r['b'],c['chunk_id']))
ex=collections.defaultdict(list)
for r in M:
    if r['excluded']: ex[r['page']].append((r['l'],r['t'],r['r'],r['b']))
ins=lambda x,y,bs:any(b[0]-1<=x<=b[2]+1 and b[1]-1<=y<=b[3]+1 for b in bs)
res={}
for pn in range(9,len(doc)+1):
    for w in doc[pn-1].get_text('words'):
        k=nz(w[4]); x,y=(w[0]+w[2])/2,(w[1]+w[3])/2
        if not k or ins(x,y,ex[pn]) or ins(x,y,img[pn]) or k in txt[pn]: continue
        reg=[r for r in M if r['page']==pn and r['l']-1<=x<=r['r']+1 and r['t']-1<=y<=r['b']+1]
        reg=min(reg,key=lambda r:(r['r']-r['l'])*(r['b']-r['t'])) if reg else None
        res.setdefault(pn,[]).append((w[4],round(x),round(y),reg and reg['region_id'],reg and reg.get('parent_id')))
print('pages',len(res),'words',sum(map(len,res.values())))
for p,v in sorted(res.items()):
    print('p',p,len(v),'parents',sorted({str(a[4]) for a in v}),'regions',sorted({a[3] for a in v if a[3]})[:12])
    print('     ',' '.join(a[0] for a in v)[:600])
json.dump(res,open('out/test_v9/hidden_words.json','w'),ensure_ascii=False)
