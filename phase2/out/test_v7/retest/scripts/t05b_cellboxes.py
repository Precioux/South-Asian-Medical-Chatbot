import json,collections,pymupdf
from PIL import Image,ImageDraw
T=[json.loads(l) for l in open('out/tables_v8.jsonl')]; M={}
for l in open('out/map_filled_v7.jsonl'):
    r=json.loads(l)
    if r['type']=='table': M[r['region_id']]=r
doc=pymupdf.open('../data/source.pdf')
tot=collections.Counter(); notab=[]; bad=[]
for t in T:
    m=M[t['region_id']]
    if t['cells']!=[{k:v for k,v in c.items() if k!='words'} for c in m['cells']]: bad.append(('map!=table',t['region_id']))
    nb=[c for c in t['cells'] if not c.get('box')]
    ns=[c for c in t['cells'] if c.get('box_source')]
    if nb: notab.append((t['region_id'],t['page'],len(nb),sum(1 for c in nb if not c['text'].strip())))
    tot['cells_nobox']+=len(nb); tot['empty_nobox']+=sum(1 for c in nb if not c['text'].strip()); tot['new']+=len(ns)
    for c in ns: tot[c['box_source']]+=1
    L,Tp,R,B=t['l'],t['t'],t['r'],t['b']; gl,gt,gr,gb=m['grid_box']
    for c in ns:
        b=c['box']
        if not(b[0]>=gl-.01 and b[1]>=gt-.01 and b[2]<=gr+.01 and b[3]<=gb+.01): bad.append(('outside grid_box',t['region_id'],c['row'],c['col']))
        if not(b[0]>=L-.01 and b[1]>=Tp-.01 and b[2]<=R+.01 and b[3]<=B+.01): bad.append(('outside l/t/r/b',t['region_id'],c['row'],c['col'],b,(L,Tp,R,B)))
        if b[2]<=b[0] or b[3]<=b[1]: bad.append(('degenerate',t['region_id'],c['row'],c['col']))
    # overlaps among new boxes
    for i,c in enumerate(ns):
        for d in ns[i+1:]:
            a,b=c['box'],d['box']; ox=min(a[2],b[2])-max(a[0],b[0]); oy=min(a[3],b[3])-max(a[1],b[1])
            if ox>3 and oy>3: bad.append(('overlap>3',t['region_id'],(c['row'],c['col']),(d['row'],d['col']),round(ox,1),round(oy,1)))
print(tot); print('tables with cells lacking box',len(notab),notab)
print('problems',len(bad)); 
for b in bad[:60]: print(b)
json.dump([list(map(str,b)) for b in bad],open('out/test_v7/retest/t05b_problems.json','w'))
