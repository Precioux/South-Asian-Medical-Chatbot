"""usage: pg.py out.png dpi page... : page renders side by side with chunk region boxes (table green, figure blue, text grey)"""
import sys,json,io,pymupdf
from PIL import Image,ImageDraw
C=list(map(json.loads,open('out/chunks_v7_256.jsonl')));doc=pymupdf.open('../data/source.pdf')
out,dpi=sys.argv[1],int(sys.argv[2]);ims=[]
for p in map(int,sys.argv[3:]):
    S=dpi/72;im=Image.open(io.BytesIO(doc[p-1].get_pixmap(dpi=dpi).tobytes('png'))).convert('RGB');d=ImageDraw.Draw(im)
    for c in C:
        for g in c['regions']:
            if g['page']==p and c['type']!='text': d.rectangle([v*S for v in g['box']],outline={'table':(0,150,0),'figure':(0,0,255)}[c['type']],width=2)
    d.rectangle([0,0,50,14],fill='yellow');d.text((3,2),f'p{p}',fill='black');ims.append(im)
W=sum(i.width for i in ims);H=max(i.height for i in ims);sh=Image.new('RGB',(W,H),'white');x=0
for i in ims: sh.paste(i,(x,0));x+=i.width
sh.save(out)
