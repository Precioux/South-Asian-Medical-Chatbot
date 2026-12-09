import json,csv,re,collections,pymupdf
L=lambda p:[json.loads(l) for l in open(p,encoding='utf-8')]
C=L('out/chunks_v8_256.jsonl');O=L('out/chunks_v7_256.jsonl');M={r['region_id']:r for r in L('out/map_filled_v8.jsonl')}
a=list(csv.reader(open('out/guideline_errata_v3.csv')));b=list(csv.reader(open('out/guideline_errata_v4.csv')))
print('v3 rows',len(a)-1,'v4',len(b)-1,'prefix identical',b[:len(a)]==a,'header',b[0])
for i,r in enumerate(b[len(a):],len(a)): print(f'E{i:02d}',r)
raw=open('out/guideline_errata_v4.csv','rb').read();print('CRLF in v4',raw.count(b'\r\n'),'v3',open('out/guideline_errata_v3.csv','rb').read().count(b'\r\n'))
Om={c['chunk_id']:c for c in O}
print('older ids changed',[(c['chunk_id'],Om[c['chunk_id']]['errata_ids'],c['errata_ids']) for c in C if c['chunk_id'] in Om and c['errata_ids']!=Om[c['chunk_id']]['errata_ids']])
for e in ('E37','E38'): print(e,[c['chunk_id'] for c in C if e in c['errata_ids']])
for i in (8377,8378,8395): print(i,M[i]['page'],M[i]['text'])
for c in C:
    if c['chunk_id'] in ('s46_infectious_endocarditis_0007','s46_infectious_endocarditis_0008'): print(c['chunk_id'],c['region_ids'],c['errata_ids'],'\n'+c['text'])
