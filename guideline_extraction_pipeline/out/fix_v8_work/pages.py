"""usage: pages.py OUT.png p1 p2 ... [--regions]  : pages side by side, optionally with region order numbers."""
import sys,json; sys.path.insert(0,'out/fix_v8_work')
import pymupdf as fitz
from PIL import Image,ImageDraw,ImageFont
M=[json.loads(l) for l in open('out/map_filled_v2.jsonl')]
D=fitz.open('../data/source.pdf'); flag='--regions' in sys.argv
ps=[int(a) for a in sys.argv[2:] if a.isdigit()]; ims=[]
for p in ps:
    z=1000/D[p-1].rect.height if not flag else 1700/D[p-1].rect.height
    pm=D[p-1].get_pixmap(matrix=fitz.Matrix(z,z)); im=Image.frombytes('RGB',(pm.width,pm.height),pm.samples); d=ImageDraw.Draw(im)
    if flag:
        for r in M:
            if r['page']!=p: continue
            b=[r['l']*z,r['t']*z,r['r']*z,r['b']*z]
            d.rectangle(b,outline=(220,0,0) if r.get('parent_id') is None else (0,150,0),width=2)
            s=f"{r['order']}"; x=max(0,b[0]-8*len(s)-4); d.rectangle([x,b[1],x+8*len(s)+3,b[1]+13],fill=(255,255,0)); d.text((x+2,b[1]+1),s,fill=(0,0,200))
    d.text((5,5),f'page {p}',fill=(200,0,0)); d.rectangle([0,0,im.width-1,im.height-1],outline=(0,0,0))
    ims.append(im)
S=Image.new('RGB',(sum(i.width for i in ims),max(i.height for i in ims)),'white'); x=0
for i in ims: S.paste(i,(x,0)); x+=i.width
S.save(sys.argv[1])
