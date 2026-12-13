from lib import *
ref=json.load(open('out/tables_3a/reference_tables.json'))['tables']
V2={x['region_id']:x for x in map(json.loads,open('out/tables_v2.jsonl'))}
print('reference entries',len(ref),'map tables with grid_source reference',sum(r.get('grid_source')=='reference' for r in R))
alias={6815:9377,3297:9379,7101:9378}
n=0;bad=[]
for t in ref:
    rid=t['rid']; m=ID.get(rid)
    if not m or m['type']!='table': rid=alias.get(rid,rid); m=ID.get(rid)
    if not m or m['type']!='table': bad.append((t['page'],t['rid'],'no table region in map')); continue
    n+=1
    a={(c['r'],c['c']):(c['rs'],c['cs'],re.sub(r'\s+',' ',c['text']).strip()) for c in t['cells']}
    b={(c['row'],c['col']):(c['row_span'],c['col_span'],re.sub(r'\s+',' ',c['text']).strip()) for c in m['cells']}
    diff=[(k,a.get(k),b.get(k)) for k in sorted(set(a)|set(b)) if a.get(k)!=b.get(k)]
    if diff or (t['nrows'],t['ncols'],t['header_rows'])!=(m['n_rows'],m['n_cols'],m['header_rows']):
        bad.append((t['page'],rid,f"{len(diff)} cells differ; shape ref {(t['nrows'],t['ncols'],t['header_rows'])} map {(m['n_rows'],m['n_cols'],m['header_rows'])}",diff[:6],m['grid_source']))
print('compared',n,'differ',len(bad))
for x in bad: print(x)
print('table verified for image tables',collections.Counter(str(r['verified']) for r in R if r.get('image_table')))
