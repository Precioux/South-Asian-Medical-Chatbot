import json,csv,collections,re,unicodedata
L=lambda p:[json.loads(l) for l in open(p,encoding='utf-8')]
A={c['chunk_id']:c for c in L('out/chunks_v7_256.jsonl')};B=L('out/chunks_v8_256.jsonl');BB={c['chunk_id']:c for c in B}
rows=list(csv.DictReader(open('out/id_map_v8.csv')))
# S4
new=set(BB)-set(A);gone=set(A)-set(BB)
print('old',len(A),'new',len(BB),len(B),'added',sorted(new),'removed',sorted(gone))
for i in A:
    if i in BB:
        d=[k for k in set(A[i])|set(BB[i]) if A[i].get(k)!=BB[i].get(k)]
        r=[r for r in rows if r['old_chunk_id']==i and r['new_chunk_id']==i]
        assert len(r)==1,i
        s=set(r[0]['change'].split(': ')[1].split(', ')) if ':' in r[0]['change'] else set()
        if set(d)!=s: print('IDMAP mismatch',i,sorted(d),r[0]['change'])
        if d: print('changed',i,A[i]['type'],sorted(d))
for r in rows:
    if r['change'].startswith('new'): print(r)
    if r['change']=='removed': print(r)
order=[c['chunk_id'] for c in B if c['chunk_id'] in A]
print('order of kept preserved',order==[i for i in A if i in BB])
for g in gone: print(g,A[g]['text'][:100],A[g]['region_ids'],A[g]['flags'],A[g]['pdf_pages'],A[g]['search_text'][:200], A[g]['image_path'])
