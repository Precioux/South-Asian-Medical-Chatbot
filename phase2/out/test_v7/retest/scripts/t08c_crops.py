import json,pymupdf,collections,random
from PIL import Image,ImageDraw
F=[json.loads(l) for l in open('out/figures_v3.jsonl')]
F2={json.loads(l)['region_id']:json.loads(l) for l in open('out/figures_v2.jsonl')}
doc=pymupdf.open('../data/source.pdf')
ch=json.load(open('out/fix_v12_work/changes12.json'))
fig=[f for f in F if f.get('image_png')]; print('figures with image',len(fig))
import os
miss=[f['region_id'] for f in fig if not os.path.exists(f['image_png']) or not os.path.exists(f['image_webp'])]; print('missing files',miss)
sizebad=[];neigh=[];cutw=[]
for f in fig:
    pg=doc[f['page']-1]; clip=f['image_clip_pt']; im=Image.open(f['image_png'])
    exp=(clip[2]-clip[0])*200/72, (clip[3]-clip[1])*200/72
    if abs(im.size[0]-exp[0])>3 or abs(im.size[1]-exp[1])>3: sizebad.append((f['region_id'],im.size,[round(x) for x in exp]))
    box=pymupdf.Rect(f['l'],f['t'],f['r'],f['b']); cr=pymupdf.Rect(clip)
    nw=[];cw=[]
    for w in pg.get_text('words'):
        wr=pymupdf.Rect(w[:4]); c=pymupdf.Point((wr.x0+wr.x1)/2,(wr.y0+wr.y1)/2)
        if wr.intersects(cr) and not box.contains(c) : nw.append(w[4])
        if wr.intersects(box) and not box.contains(wr) and box.contains(c)==False: pass
        if box.contains(c) and not box.contains(wr) and (wr.x0<box.x0-0.3 or wr.x1>box.x1+0.3 or wr.y0<box.y0-0.3 or wr.y1>box.y1+0.3): cw.append(w[4])
    if nw: neigh.append((f['region_id'],f['page'],f['image_margin_pt'],nw[:6]))
    if cw: cutw.append((f['region_id'],f['page'],cw[:5]))
print('png size != clip',len(sizebad),sizebad[:10])
print('crops containing text-layer words whose centre is outside the box:',len(neigh)); 
for n in neigh: print('  ',n)
print('words cut by the picture box itself',len(cutw),cutw)
print('changes12 cut_by_box',[(c[0],c[1],c[2][:3]) for c in ch['cut_by_box']])
