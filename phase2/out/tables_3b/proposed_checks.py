"""Candidate extra flags (measured only, not applied): (1) docling header rows but row 0 neither bold nor shaded;
(2) the ruled frame runs past the table box (a vertical line starting inside the box ends > 8 pt below or above it)."""
import sys,glob; sys.path.insert(0,'out/tables_3b')
from lib import *
T=[t for t in json.load(open('out/tables_3b/auto.json')) if not t['image_table']]
def frame_out(t):
    x0,y0,x1,y1=t['box']; segs=[]
    for d in PDF[t['page']-1].get_drawings():
        for it in d['items']:
            if it[0]=='l' and abs(it[1].x-it[2].x)<1: segs.append((it[1].x,min(it[1].y,it[2].y),max(it[1].y,it[2].y)))
            elif it[0]=='re' and it[1].width<2: segs.append((it[1].x0,it[1].y0,it[1].y1))
    return any(x0-5<=x<=x1+5 and ((y0<=a<=y1+2 and b>y1+8) or (y0-2<=b<=y1 and a<y0-8)) for x,a,b in segs)
res={t['region_id']:dict(header_style=bool(t['header_rows'] and not header_like(t['page'],t['cells'])),frame=frame_out(t),flagged=t['flagged']) for t in T}
spot={}
for f in glob.glob(D+'/spot/*.json'): s=json.load(open(f)); spot[s['rid']]=s
json.dump(res,open(D+'/proposed_checks.json','w'))
for k in ('header_style','frame'):
    new=[r for r,v in res.items() if v[k] and not v['flagged']]
    print(k,'unflagged tables newly flagged:',len(new),'| in spot sample:',{r:spot[r]['wrong'] for r in new if r in spot})
both=[r for r,v in res.items() if (v['header_style'] or v['frame']) and not v['flagged']]
print('either: newly flagged',len(both),'of',sum(not v['flagged'] for v in res.values()))
print('spot wrong:',{r:(s['kind']) for r,s in spot.items() if s['wrong']},'of',len(spot))
T={t['region_id']:t for t in T}
ims=[]
for r in (6450,5363):
    draw(dict(T[r],cells=[]),D+'/_t.png',dpi=90); ims.append(Image.open(D+'/_t.png').copy()); print(r,T[r]['page']); print(grid_text(T[r])[:420])
M=Image.new('RGB',(max(i.width for i in ims),sum(i.height+10 for i in ims)),(0,150,0)); y=0
for i in ims: M.paste(i,(0,y)); y+=i.height+10
M.save(D+'/spot/wrong_B.png')
