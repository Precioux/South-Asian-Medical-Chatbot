import json,collections,csv,math
O='out/'
def L(f): return [json.loads(l) for l in open(O+f,encoding='utf-8')]
R5=L('map_filled_v7.jsonl'); R4=L('map_filled_v6.jsonl'); T6=L('tables_v8.jsonl'); T5=L('tables_v7.jsonl')
P10=L('page_text_v10.jsonl'); P9=L('page_text_v10.jsonl'); F1=L('figures_v2.jsonl'); F2=L('figures_v3.jsonl')
fails=[]
def F(m): fails.append(m)
def chk(name,rs,req):
    ids=set(); 
    for r in rs:
        for k,t in req.items():
            if k not in r: F(f'{name} {r.get("region_id")}: missing {k}')
            elif r[k] is not None and not isinstance(r[k],t): F(f'{name} {r["region_id"]}: {k} type {type(r[k]).__name__}')
        if r['region_id'] in ids: F(f'{name}: dup id {r["region_id"]}')
        ids.add(r['region_id'])
        for k in 'ltrb':
            if isinstance(r.get(k),float) and (math.isnan(r[k]) or math.isinf(r[k])): F(f'{name} {r["region_id"]} nan {k}')
        if r['r']<r['l'] or r['b']<r['t']: F(f'{name} {r["region_id"]}: negative box {r["l"],r["t"],r["r"],r["b"]}') if r.get('page')!=1 else None
    return ids
req={'region_id':int,'page':int,'l':(int,float),'t':(int,float),'r':(int,float),'b':(int,float),'type':str,'order':int,'text':str,'source':str}
ids=chk('map',R5,req); 
for nm,rs in [('tables',T6),('page_text',P10),('figures_v3',F2),('figures_v2',F1)]:
    i=chk(nm,rs,{'region_id':int,'page':int,'l':(int,float),'t':(int,float),'r':(int,float),'b':(int,float)})
    if not i<=ids: F(f'{nm}: ids not in map {sorted(i-ids)[:5]}')
print('ids',len(ids),min(ids),max(ids), 'contiguous',ids==set(range(len(ids))))
M={r['region_id']:r for r in R5}
links=['parent_id','caption_of','continues_from','continues_to','caption_for','nested_in','split_from','duplicate_of','header_from','used_as_caption']
for r in R5:
    for k in links:
        v=r.get(k)
        if v is None: continue
        vs=v if isinstance(v,list) else [v]
        for x in vs:
            if isinstance(x,int) and x not in ids: F(f'map {r["region_id"]}: {k}->{x} invalid')
    for k in ('caption_region_ids','referenced_by'):
        pass
# rule B vs previous: count of non-null
def cnt(rs,k): return sum(1 for r in rs if r.get(k) is not None)
for k in ['parent_id','caption_of','continues_from','docling_ref']:
    print(k,'v4',cnt(R4,k),'v5',cnt(R5,k))
# addressing equality for ids in both
M4={r['region_id']:r for r in R4}
for k in ['page','l','t','r','b','region_id','docling_ref','parent_id','caption_of','continues_from']:
    d=[i for i in M4 if i in M and M4[i].get(k)!=M[i].get(k)]
    print('addr diff',k,len(d),d[:5])
    for i in d: F(f'map vs v4 {i}: {k} changed {M4[i].get(k)} -> {M[i].get(k)}')
print('ids only v4',len(set(M4)-set(M)),'only v5',len(set(M)-set(M4)))
# fields lost
lost=collections.Counter(); chg=collections.Counter()
for i,r4 in M4.items():
    for k in r4:
        if k not in M[i]: lost[k]+=1
        elif k not in('text','words','cells','order') and r4[k]!=M[i][k]: chg[k]+=1
print('fields lost v4->v5',lost); print('fields changed',chg)
for k,n in lost.items(): F(f'field {k} lost in {n} regions (v4->v5)')
# tables v6 vs v5
T5d={t['region_id']:t for t in T5}; T6d={t['region_id']:t for t in T6}
l2=collections.Counter()
for i,t in T5d.items():
    for k in t:
        if k not in T6d[i]: l2[k]+=1
print('tables fields lost',l2, 'ids',set(T5d)==set(T6d))
# page_text v10 vs v9
P9d={r['region_id']:r for r in P9}; l3=collections.Counter(); c3=collections.Counter()
for r in P10:
    for k in P9d[r['region_id']]:
        if k not in r: l3[k]+=1
        elif r[k]!=P9d[r['region_id']][k]: c3[k]+=1
print('page_text lost',l3,'changed',c3, set(P9d)==set(r['region_id'] for r in P10))
# links in tables/page_text/figures
for nm,rs in [('tables',T6),('page_text',P10),('figures_v3',F2)]:
    for r in rs:
        for k in ['parent_id','caption_of','continues_from','continues_to','header_from','nested_in']:
            v=r.get(k)
            if isinstance(v,int) and v not in ids: F(f'{nm} {r["region_id"]}: {k}->{v} invalid')
# consistency map vs tables / page_text addressing
for nm,rs in [('tables',T6),('page_text',P10),('figures_v3',F2)]:
    for r in rs:
        m=M[r['region_id']]
        for k in ['page','l','t','r','b','docling_ref','parent_id','caption_of','continues_from']:
            if k in r and r[k]!=m.get(k) and not (k in('l','t','r','b') and abs((r[k] or 0)-(m.get(k) or 0))<1e-9): F(f'{nm} {r["region_id"]}: {k} {r[k]} != map {m.get(k)}')
# reciprocity
for r in R5:
    if r.get('continues_to') is not None and M[r['continues_to']].get('continues_from')!=r['region_id']: F(f'continues_to {r["region_id"]} not reciprocal')
    if r.get('continues_from') is not None and r['type']=='table' and M[r['continues_from']].get('continues_to')!=r['region_id']: F(f'table continues_from {r["region_id"]} not reciprocal')
# cells fields
for t in T6:
    for c in t['cells']:
        for k in ('r','c','text'):
            if k not in c and k not in ('r','c'): pass
print('cell keys',collections.Counter(k for t in T6 for c in t['cells'] for k in c))
# show_image_only
for r in R5:
    if r.get('show_image_only'):
        import os
        print('img',r['region_id'],r['table_image'],os.path.exists(O+r['table_image']))
        if not os.path.exists(O+r['table_image']): F(f'{r["region_id"]} image missing')
# figure image files
import os
mi=[r['region_id'] for r in R5 if r.get('image_png') and not (os.path.exists(r['image_png']) and os.path.exists(r['image_webp']))]
print('missing fig images',mi); 
for i in mi: F(f'fig {i} image missing')
# table region fields in map equal tables_v7
for t in T6:
    m=M[t['region_id']]
    if [{k:v for k,v in c.items() if k!='words'} for c in m['cells']]!=t['cells']: F(f'table {t["region_id"]} cells differ map vs tables_v7')
    for k in ['verified','header_rows','n_rows','n_cols','grid_source','continues_to','header_from']:
        if m.get(k)!=t.get(k): F(f'table {t["region_id"]} {k} map {m.get(k)} vs {t.get(k)}')
for r in R5:
    if r['type'] not in('table','picture','page_background') and r['region_id'] in {p['region_id'] for p in P10}: pass
PD={p['region_id']:p for p in P10}
for r in R5:
    if r['region_id'] in PD and r['type']!='table' and r['type']!='picture' and PD[r['region_id']]['text']!=r['text']: F(f'text map vs page_text {r["region_id"]}')
print('FAILS',len(fails)); 
for f in fails[:60]: print(f)
open('out/test_v7/retest/t01_failures.txt','w').write('\n'.join(fails))
