import sys,statistics; sys.path.insert(0,'out/test_v7/retest/scripts')
from lib import *
res=[];strong=[]
for p in range(1,475):
    pw=poppler()[p]
    units=[]
    for r in PAGE[p]:
        ws=list(r.get('words') or [])+list(r.get('words_outside_cells') or [])
        for c in r.get('cells') or []: ws+=c['words']
        if ws and r['type']!='page_footer': units.append((r,ws))
    rank={}
    for r,ws in units:
        idx=[]
        for w in ws:
            cx,cy=(w[1]+w[3])/2,(w[2]+w[4])/2
            h=[k for k,q in enumerate(pw) if q[0]-0.5<=cx<=q[2]+0.5 and q[1]-0.5<=cy<=q[3]+0.5]
            if h: idx.append(h[0])
        if idx: rank[r['region_id']]=statistics.median(idx)
    seq=[r['region_id'] for r,_ in units if r['region_id'] in rank]
    eng=sorted(seq,key=lambda i:rank[i])
    if seq!=eng:
        inv=sum(rank[seq[a]]>rank[seq[b]] for a in range(len(seq)) for b in range(a+1,len(seq)))
        res.append((p,len(seq),inv,' '.join(map(str,seq)),' '.join(map(str,eng))))
    # strong: a later region lies wholly above an earlier one and they share horizontal extent
    for a,(r1,_) in enumerate(units):
        for r2,_ in units[a+1:]:
            if r2['b']<=r1['t']+1 and min(r1['r'],r2['r'])-max(r1['l'],r2['l'])>10:
                strong.append((p,r1['region_id'],r2['region_id'],(r1.get('text') or r1['type'])[:50],(r2.get('text') or r2['type'])[:50],r1.get('parent_id'),r2.get('parent_id')))
write_csv('t06_page_order_differs.csv',['page','regions','inversions','map_order','poppler_order'],res)
write_csv('t06_order_later_region_above.csv',['page','earlier_in_map','later_in_map_but_above','text_earlier','text_later','parent1','parent2'],strong)
print('pages whose order differs from Poppler',len(res),'of 474'); print([r[0] for r in res])
print('strong inversions',len(strong),'pages',len({s[0] for s in strong}),collections.Counter(s[0] for s in strong))
for s in strong: print(s[0],s[1],s[2],'|',s[3][:40],'|ABOVE:',s[4][:40],s[5],s[6])
