"""Word order INSIDE each text region / table cell: map order vs geometric line order built from the map word boxes
confirmed against the independent engine (pdfium char stream order)."""
import sys; sys.path.insert(0,'out/test_v7/retest/scripts')
from lib import *
def sq(s): return re.sub(r'[\s•Ε]','',clean(s))
def geo(ws):
    """line clustering by vertical overlap (>=50% of the smaller height) with the line's tallest word, then by x."""
    L=[]
    for w in sorted(ws,key=lambda w:-(w[4]-w[2])):   # tallest first: they define the lines
        for l in L:
            ov=min(w[4],l[1])-max(w[2],l[0])
            if ov>=0.5*min(w[4]-w[2],l[1]-l[0]): l[2].append(w); break
        else: L.append([w[2],w[4],[w]])
    return [w for l in sorted(L,key=lambda l:l[0]+l[1]) for w in sorted(l[2],key=lambda w:w[1])]
def stream(p,ws):
    """order of the words in the pdfium content stream (independent engine): first char index inside each box."""
    cs=chars(p); out=[]
    for w in ws:
        idx=[c[5] for c in cs if not c[0].isspace() and w[1]-0.5<=(c[1]+c[3])/2<=w[3]+0.5 and w[2]<=(c[2]+c[4])/2<=w[4]]
        out.append((min(idx) if idx else 10**9,w))
    return [w for _,w in sorted(out,key=lambda x:x[0])]
fails=[];n=0
for r in R:
    conts=[]
    if TEXTLIKE(r) and r['words']: conts.append((None,r['words']))
    for k,c in enumerate(r.get('cells') or []):
        if c['words']: conts.append((k,c['words']))
    for k,ws in conts:
        n+=1
        if len(ws)<2: continue
        m=sq(' '.join(w[5] for w in ws)); g=sq(' '.join(w[5] for w in geo(ws)))
        if m==g: continue
        s=sq(' '.join(w[5] for w in stream(r['page'],ws)))
        fails.append((r['page'],r['region_id'],'' if k is None else k,r['type'],'engine stream agrees with geometry' if s==g else ('engine stream agrees with MAP' if s==m else 'all three differ'),
             ' '.join(w[5] for w in ws),' '.join(w[5] for w in geo(ws))))
write_csv('t06_inregion_order.csv',['page','region_id','cell','type','verdict_hint','map_order','geometric_order'],fails)
print('containers checked',n,'differ',len(fails),collections.Counter(f[4] for f in fails),collections.Counter(f[3] for f in fails))
for f in fails: 
    a=f[5].split(); b=f[6].split()
    i=next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y),min(len(a),len(b)))
    print(f[0],f[1],f[2],f[4][14:20],'| MAP:',' '.join(a[max(0,i-2):i+6])[:70],'| GEO:',' '.join(b[max(0,i-2):i+6])[:70])
