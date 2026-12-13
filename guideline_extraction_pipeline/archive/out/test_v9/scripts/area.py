import json,sys,pymupdf
M=list(map(json.loads,open('out/map_filled_v8.jsonl')))
C=list(map(json.loads,open('out/chunks_v7_256.jsonl')))
doc=pymupdf.open('../data/source.pdf')
def area(p,b):
    ws=[w for w in doc[p-1].get_text('words') if b[0]<=(w[0]+w[2])/2<=b[2] and b[1]<=(w[1]+w[3])/2<=b[3]]
    print(f'## p{p} {b}: {len(ws)} words:',' '.join(w[4] for w in ws)[:700])
    for r in M:
        if r['page']==p and r['r']>b[0] and r['l']<b[2] and r['b']>b[1] and r['t']<b[3]:
            cs=[c['chunk_id'][:3]+c['chunk_id'][-5:] for c in C if r['region_id'] in c['region_ids']]
            print('  ',r['region_id'],r['type'],r['excluded'],r.get('parent_id'),[round(r[k]) for k in 'ltrb'],cs,(r.get('text') or '')[:70])
for p,b in [(77,(342,552,530,672)),(78,(317,207,526,312)),(78,(70,577,541,616)),(289,(90,468,511,749)),(346,(228,309,421,349))]: area(p,b)
print('---- geometric: PDF words whose centre is in no chunk region box and no excluded box (p9+)')
import collections
for pn in range(9,len(doc)+1):
    bs=[g['box'] for c in C for g in c['regions'] if g['page']==pn]+[[r['l'],r['t'],r['r'],r['b']] for r in M if r['page']==pn and r['excluded']]
    v=[w for w in doc[pn-1].get_text('words') if not any(b[0]-1<=(w[0]+w[2])/2<=b[2]+1 and b[1]-1<=(w[1]+w[3])/2<=b[3]+1 for b in bs)]
    if v: print(pn,len(v),[round(min(w[0] for w in v)),round(min(w[1] for w in v)),round(max(w[2] for w in v)),round(max(w[3] for w in v))],' '.join(w[4] for w in v)[:200])
area(336,(0,600,150,640)); area(34,(60,355,440,625))
for c in C:
    if c['chunk_id'] in('s36_chronic_heart_failure_0005',): print(c['chunk_id'],c['image_path'],repr(c['text']),c['search_text'][:200])
    if c['type']=='figure' and c['regions'][0]['page'] in(336,): print(c['chunk_id'],repr(c['text']),c['figure_id'])
