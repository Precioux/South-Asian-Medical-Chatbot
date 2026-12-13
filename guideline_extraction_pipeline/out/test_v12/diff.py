import json,csv,sys,difflib
L=lambda p:[json.loads(l) for l in open(p)]
a=L('test_v11/chunks_v9_as_tested.jsonl');m=L('chunks_v9_256.jsonl');b=L('chunks_v10_256.jsonl')
print(len(a),len(m),len(b))
print('ids same',[x['chunk_id'] for x in a]==[x['chunk_id'] for x in b]==[x['chunk_id'] for x in m])
A={x['chunk_id']:x for x in a};M={x['chunk_id']:x for x in m}
ch={r['chunk_id']:r for r in csv.DictReader(open('test_v12/changed.tsv'),delimiter='\t')}
real={x['chunk_id'] for x in b if x!=A[x['chunk_id']]}
real16={x['chunk_id'] for x in b if x!=M[x['chunk_id']]}
real15={k for k in A if A[k]!=M[k]}
print('real',len(real),'listed',len(ch),'missing',real-set(ch),'extra',set(ch)-real)
print('flag1 wrong',[(k,r['changed_after_test_v11'],k in real15) for k,r in ch.items() if (r['changed_after_test_v11']=='1')!=(k in real15)])
print('flag16 wrong',[(k,r['changed_in_step16'],k in real16) for k,r in ch.items() if (r['changed_in_step16']=='1')!=(k in real16)])
with open('test_v12/diff.txt','w') as f:
  for x in b:
    k=x['chunk_id']
    if k not in real: continue
    o=A[k]
    f.write(f"\n=================== {k} table {x.get('table_id')} pages {x['pdf_pages']} printed {x['printed_pages']}\n")
    for key in sorted(set(o)|set(x)):
        if o.get(key)!=x.get(key):
            if key in('text','embed_text','search_text'):
                f.write(f"--- {key}\n"+'\n'.join(difflib.unified_diff((o.get(key) or '').split('\n'),(x.get(key) or '').split('\n'),lineterm='',n=0))+'\n')
            elif key in ('regions',):
                ol=[json.dumps(r) for r in o[key]];nl=[json.dumps(r) for r in x[key]]
                f.write(f"--- regions removed {[r for r in ol if r not in nl]}\n    added {[r for r in nl if r not in ol]}\n")
            elif key=='region_ids':
                f.write(f"--- region_ids -{set(o[key])-set(x[key])} +{set(x[key])-set(o[key])}\n")
            else: f.write(f"--- {key}: {o.get(key)} -> {x.get(key)}\n")
    f.write("=== FULL TEXT\n"+x['text']+"\n")
