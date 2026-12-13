import sys,csv; sys.path.insert(0,'out/test_v1/v2/scripts')
from lib import *
from PIL import Image,ImageDraw,ImageFont
try: FT=ImageFont.load_default(size=13); FB=ImageFont.load_default(size=22)
except TypeError: FT=FB=ImageFont.load_default()
def draw(p,scale=1.4,rows=()):
    im=DOC[p-1].render(scale=scale).to_pil().convert('RGB'); d=ImageDraw.Draw(im)
    for r in PAGE[p]:
        col={'table':(0,150,0),'picture':(200,0,200),'page_background':(200,0,200)}.get(r['type'],(30,80,255))
        if r.get('excluded'): col=(150,150,150)
        d.rectangle([v*scale for v in box(r)],outline=col,width=2)
        if r['type']=='table':
            for c in r['cells']:
                if c['box']: d.rectangle([v*scale for v in c['box']],outline=(255,140,0),width=1)
        x,y=r['l']*scale,r['t']*scale
        s=str(r['order']); d.rectangle([max(0,x-24),y,max(0,x-24)+22,y+14],fill=col); d.text((max(0,x-23),y),s,fill='white',font=FT)
    d.rectangle([0,0,110,28],fill='yellow'); d.text((4,2),f'p{p}',fill='black',font=FB)
    return im
def sheet(pages,name,cols=4,w=480):
    ims=[]
    for p in pages:
        i=draw(p,1.4); ims.append(i.resize((w,int(i.height*w/i.width))))
    H=max(i.height for i in ims); rows=(len(ims)+cols-1)//cols
    s=Image.new('RGB',(cols*w+cols*4,rows*(H+4)),(60,60,60))
    for k,i in enumerate(ims): s.paste(i,((k%cols)*(w+4),(k//cols)*(H+4)))
    s.save(f'{T}/figs/{name}.png')
