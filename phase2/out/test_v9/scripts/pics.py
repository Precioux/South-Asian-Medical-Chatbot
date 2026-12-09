import json,collections,os
M={r['region_id']:r for r in map(json.loads,open('out/map_filled_v8.jsonl'))}
C=list(map(json.loads,open('out/chunks_v7_256.jsonl')))
inc=collections.defaultdict(list)
for c in C:
    for i in c['region_ids']: inc[i].append(c)
cnt=collections.Counter()
for r in M.values():
    if r['type'] not in('picture','page_background'):continue
    cs=inc.get(r['region_id'],[])
    own=[c for c in cs if c['figure_id']==r['region_id']]
    cls=r.get('figure_class')
    if r['excluded']: cnt['excl',cls]+=1; continue
    if own and own[0]['image_path']: cnt['own image',cls]+=1; continue
    print(r['page'],r['region_id'],r['type'],cls,'box',[round(r[k]) for k in 'ltrb'],'->',[(c['chunk_id'],c['type'],c['figure_id'],c['table_id'],bool(c['image_path'])) for c in cs][:4],'nested',r.get('nested_in'),'parent',r.get('parent_id'))
print(cnt)
