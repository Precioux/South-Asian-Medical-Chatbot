import json,difflib
o={}; n={}
O=[json.loads(l) for l in open('out/test_v7/chunks_v5_as_tested.jsonl')]; N=[json.loads(l) for l in open('out/chunks_v5_256.jsonl')]
print(len(O),len(N),[c['chunk_id'] for c in O]==[c['chunk_id'] for c in N])
exp=set(json.load(open('out/test_v7/changed_since_tested.json')))
d=[]
for a,b in zip(O,N):
    if a!=b:
        d.append(b['chunk_id']); 
        print('==',b['chunk_id'],'fields:',[k for k in set(a)|set(b) if a.get(k)!=b.get(k)])
        for k in ('text','search_text','embed_text'):
            if a.get(k)!=b.get(k):
                print(' ',k); 
                for l in difflib.unified_diff(a[k].split('\n'),b[k].split('\n'),lineterm='',n=0): print('    ',l[:230])
        for k in set(a)|set(b):
            if k not in('text','search_text','embed_text') and a.get(k)!=b.get(k): print(' ',k,str(a.get(k))[:300],'->',str(b.get(k))[:300])
print(set(d)==exp, set(d)^exp)
