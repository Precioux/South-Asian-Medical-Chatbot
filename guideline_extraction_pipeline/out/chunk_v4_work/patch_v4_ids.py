p='out/chunk_v4_work/chunk_v4.py'; s=open(p).read()
a="# ------------------------------------------------------------------ write"
assert s.count(a)==1
new='''# ------------------------------------------------------------------ stable ids: keep the id of every chunk that still exists
OLD=[json.loads(l) for l in open(f'{OUT}/chunks_v3_256.jsonl',encoding='utf-8')]
def own_of(c): return frozenset(e['region_id'] for e in c['regions'] if not e.get('overlap_only'))
prefix=lambda cid:cid.rsplit('_',1)[0]
used=set(); newid={}; how={}
for kind,key in(('table','table_id'),('figure','figure_id')):
    oldg=collections.defaultdict(list); newg=collections.defaultdict(list)
    for c in OLD:
        if c['type']==kind: oldg[c[key]].append(c)
    for c in chunks:
        if c['type']==kind: newg[c[key]].append(c)
    for k,ncs in newg.items():
        ocs=sorted(oldg.get(k,[]),key=lambda c:(c['parts']['part'] if c['parts'] else 0))
        for i,c in enumerate(ncs):
            if i<len(ocs): newid[c['chunk_id']]=ocs[i]['chunk_id']; used.add(ocs[i]['chunk_id']); how[c['chunk_id']]=ocs[i]
oldt=[c for c in OLD if c['type']=='text']; cand=[]
for c in chunks:
    if c['type']!='text': continue
    o=own_of(c)
    for oc in oldt:
        j=len(o&own_of(oc))/max(1,len(o|own_of(oc)))
        if j>=0.5: cand.append((j,c['chunk_id'],oc['chunk_id']))
cand.sort(key=lambda x:(-x[0],x[1]))
oldby={c['chunk_id']:c for c in OLD}
for j,nid,oid in cand:
    if nid in newid or oid in used: continue
    newid[nid]=oid; used.add(oid); how[nid]=oldby[oid]
maxk=collections.defaultdict(int)
for c in OLD: maxk[prefix(c['chunk_id'])]=max(maxk[prefix(c['chunk_id'])],int(c['chunk_id'].rsplit('_',1)[1]))
rows=[]
for c in chunks:
    old=how.get(c['chunk_id'])
    if c['chunk_id'] in newid: nid=newid[c['chunk_id']]
    else:
        pf=prefix(c['chunk_id']); maxk[pf]+=1; nid=f"{pf}_{maxk[pf]:04d}"
    c['chunk_id']=nid
    if old is None: change='new chunk'
    else:
        diffs=[f for f in ('text','search_text','region_ids','parts') if old.get(f)!=c.get(f)]
        change='unchanged' if not diffs else 'modified: '+', '.join(diffs)
    rows.append((old['chunk_id'] if old else '',nid,change))
newids={c['chunk_id'] for c in chunks}
for oc in OLD:
    if oc['chunk_id'] not in newids:
        reason='removed'
        if oc['type']=='text' and all(M[r]['excluded'] for r in own_of(oc)): reason='removed: all regions now excluded (reference list)'
        rows.append((oc['chunk_id'],'',reason))
import csv as _csv
with open(f'{OUT}/id_map.csv','w',newline='',encoding='utf-8') as f:
    w=_csv.writer(f); w.writerow(['old_chunk_id','new_chunk_id','change']); w.writerows(rows)
print('id map:',collections.Counter(r[2].split(':')[0] for r in rows))
'''
s=s.replace(a,new+a)
s=s.replace("if OUT=='out': assert not os.path.exists(FINAL),'exists: '+FINAL","if OUT=='out': assert not os.path.exists(FINAL) and not os.path.exists('out/id_map.csv'),'exists: '+FINAL")
open(p,'w').write(s)
