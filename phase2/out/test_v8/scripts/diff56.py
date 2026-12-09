import json,collections,csv
load=lambda p:[json.loads(l) for l in open(p)]
A=load('out/chunks_v5_256.jsonl'); B=load('out/chunks_v6_256.jsonl')
print('n',len(A),len(B),'same ids same order',[c['chunk_id'] for c in A]==[c['chunk_id'] for c in B])
ch=collections.Counter(); tx=[]; fig=[]
for a,b in zip(A,B):
    d=[k for k in set(a)|set(b) if a.get(k)!=b.get(k)]
    if d:
        ch[(a['type'],tuple(sorted(d)))]+=1
        if a['type']=='text': tx.append((a['chunk_id'],d))
print('text chunks changed',tx)
for k,v in sorted(ch.items(),key=str): print(v,k)
# v6 invariants on table chunks
bad=[]
for a,b in zip(A,B):
    if a['type']=='table':
        for k in('region_ids','regions','table_id','pdf_pages','printed_pages','search_text','image_path','verified','show_image_only','errata_ids','flags','section','chapter'):
            if a.get(k)!=b.get(k): bad.append((a['chunk_id'],k))
        if a['parts']['rows']!=b['parts']['rows'] or a['parts']['part']!=b['parts']['part'] or a['parts']['of']!=b['parts']['of']: bad.append((a['chunk_id'],'parts'))
print('table split/fields changed',bad[:20],len(bad))
rows=list(csv.DictReader(open('out/id_map_v6.csv')))
print(rows[0].keys())
mism=[]
Bd={c['chunk_id']:c for c in B}; Ad={c['chunk_id']:c for c in A}
for r in rows:
    o,n,ch_=list(r.values())[:3]
    same_text=Ad[o]['text']==Bd[n]['text']; same=Ad[o]==Bd[n]
    mism.append((ch_,same_text,same))
print('id_map change vs (text equal, record equal)',collections.Counter(mism))
# image paths
import os
fp=[b for b in B if b['type']=='figure']
print('fig webp',collections.Counter((b['image_path'] or '').startswith('figures_v3/webp/') for b in fp),'missing',[b['chunk_id'] for b in fp if not os.path.exists('out/'+(b['image_path'] or 'x'))])
from PIL import Image
mm=[]
for a,b in zip(A,B):
    if a['type']=='figure' and a['image_path'] and b['image_path']:
        if os.path.splitext(os.path.basename(a['image_path']))[0]!=os.path.splitext(os.path.basename(b['image_path']))[0]: mm.append(b['chunk_id'])
        else:
            if Image.open('out/'+a['image_path']).size!=Image.open('out/'+b['image_path']).size: mm.append((b['chunk_id'],'size'))
print('image basename/size mismatch',mm)
# map / figures v7->v8
for old,new in(('map_filled_v7','map_filled_v8'),('figures_v3','figures_v4')):
    X=load(f'out/{old}.jsonl'); Y=load(f'out/{new}.jsonl'); c=collections.Counter(); ids=[]
    assert len(X)==len(Y)
    for x,y in zip(X,Y):
        d=tuple(sorted(k for k in set(x)|set(y) if x.get(k)!=y.get(k)))
        if d: c[d]+=1; ids.append(x['region_id'])
    print(new,len(Y),dict(c),len(ids))
    allids={r['region_id'] for r in Y}
    for k in('parent_id','caption_of','continues_from','docling_ref'):
        print(' ',k,sum(r.get(k) is not None for r in X),sum(r.get(k) is not None for r in Y), 'bad links' if k!='docling_ref' else '', sum(1 for r in Y if k!='docling_ref' and r.get(k) is not None and r[k] not in allids))
