import json,collections,unicodedata,csv
L=lambda f:[json.loads(l) for l in open('out/'+f,encoding='utf-8')]
R6=L('map_filled_v7.jsonl');R5={r['region_id']:r for r in L('map_filled_v6.jsonl')};F2={r['region_id']:r for r in L('figures_v3.jsonl')}
T7=L('tables_v8.jsonl');T6={t['region_id']:t for t in L('tables_v7.jsonl')}
bad=[]
# (b) order
pg=collections.defaultdict(list)
for r in R6: pg[r['page']].append(r)
nonint=[r['region_id'] for r in R6 if type(r['order']) is not int]
noncons=[p for p,rs in pg.items() if sorted(r['order'] for r in rs)!=list(range(len(rs)))]
print('order non-int',len(nonint),nonint[:5],'pages not consecutive 0..n-1',noncons[:10])
# does the integer order preserve v5 relative order?
chg=0;flip=0
for p,rs in pg.items():
    a=sorted(rs,key=lambda r:R5[r['region_id']]['order']); b=sorted(rs,key=lambda r:r['order'])
    if [x['region_id'] for x in a]!=[x['region_id'] for x in b]: flip+=1
print('pages whose relative order differs from v5:',flip)
# (a) ocr
n=0;m=0
for r in R6:
    if r['type']=='picture' and 'ocr_text' in r:
        n+=1
        if r['ocr_text']!=F2.get(r['region_id'],{}).get('ocr_text'): m+=1;print('ocr differs',r['region_id'])
print('pictures with ocr_text',n,'differ from figures_v3',m, 'newline/<| in map ocr:',sum(1 for r in R6 if r['type']=='picture' and r.get('ocr_text') and ('\n' in r['ocr_text'] or '<|' in r['ocr_text'])))
# (c) printed_page
c=collections.Counter()
for r in R6:
    o=R5[r['region_id']]
    if r['printed_page']!=o['printed_page']: c[(r['page'],o['printed_page'],r['printed_page'])]+=1
print('printed_page changes',dict(c))
foot={p:[r['text'] for r in pg[p] if r['type']=='page_footer'] for p in (11,12,13)};print('footers',foot)
viol=[r['region_id'] for r in R6 if r['page'] not in(11,12,13) and r['printed_page'] is not None and r['printed_page']!=r['page']-13]
print('printed != pdf-13 outside p11-13:',len(viol),viol[:10])
print('types of printed_page',collections.Counter(type(r['printed_page']).__name__ for r in R6))
print('p11-13 regions with printed_page != footer:',[r['region_id'] for r in R6 if r['page'] in(11,12,13) and r['printed_page']!=foot[r['page']][0].strip()][:5])
# other fields changed
d=collections.Counter()
for r in R6:
    o=R5[r['region_id']]
    for k in set(r)|set(o):
        if k in('order',):continue
        if r.get(k)!=o.get(k): d[k]+=1
print('changed fields (excl order)',d)
# tables v7 vs v6
dd=collections.Counter()
for t in T7:
    o=T6[t['region_id']]
    for k in set(t)|set(o):
        if t.get(k)!=o.get(k): dd[k]+=1
print('tables v7 vs v6 changed',dd, len(T7),len(T6))
# tables in map == tables_v8 order
print('table order == map order',all(t['order']==next(r for r in R6 if r['region_id']==t['region_id'])['order'] for t in T7))
# excluded
ex6={r['region_id'] for r in R6 if r['excluded']};ex5={i for i,r in R5.items() if r['excluded']}
print('excluded v6',len(ex6),'v5',len(ex5),'new',len(ex6-ex5),'unexcluded',len(ex5-ex6))
print('new reasons',collections.Counter(next(r for r in R6 if r['region_id']==i)['exclude_reason'] for i in ex6-ex5))
print('new by type',collections.Counter(next(r for r in R6 if r['region_id']==i)['type'] for i in ex6-ex5))
print('new by section',collections.Counter(str(next(r for r in R6 if r['region_id']==i).get('section_number')) for i in ex6-ex5))
