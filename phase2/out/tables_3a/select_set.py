import json,random
SEED=7; random.seed(SEED)
f={x['region_id']:x for x in json.load(open('out/tables_3a/table_features.json'))}
rs={}
for l in open('out/page_text_v5.jsonl'):
    r=json.loads(l); rs[r['region_id']]=r
must={2303:'must',2305:'must',2309:'must',5717:'must',6815:'must',6871:'must',8117:'must',8423:'must',3297:'must'}
sel=dict(must)
def pick(name,cands,n):
    cands=[c for c in sorted(cands) if c not in sel and rs[c]['page'] not in (115,116,282,340,341,405,421,169)]
    for c in random.sample(cands,n): sel[c]=name
F=list(f.values())
pick('merged',[x['region_id'] for x in F if x['spans']>0 and x['hlines']>5 and 20<x['words']<140],4)
pick('simple',[x['region_id'] for x in F if x['spans']==0 and x['hlines']>5 and x['vlines']>5 and not x['cont'] and 20<x['words']<150],2)
pick('continued',[x['region_id'] for x in F if x['cont'] and x['words']>20],3)
pick('noline',[x['region_id'] for x in F if x['hlines']+x['vlines']<=3 and x['words']>=25],2)
pic=[5513,6065,6667,6713,7101,7132,8171,8326,8651,8689,8709,8724]
pick('inpicture',pic,2)
pick('image',[x['region_id'] for x in F if x['words']==0],3)
out=[dict(region_id=k,page=rs[k]['page'],kind_selected=v,type=rs[k]['type'],bbox=[rs[k][a] for a in 'ltrb']) for k,v in sel.items()]
json.dump(dict(seed=SEED,tables=out),open('out/tables_3a/reference_set.json','w'),indent=1)
for o in sorted(out,key=lambda o:o['page']): print(o['page'],o['region_id'],o['kind_selected'],o['type'])
print(len(out))
