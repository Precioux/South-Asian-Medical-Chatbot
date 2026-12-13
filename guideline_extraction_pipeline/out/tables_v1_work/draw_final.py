"""Draw tables of out/tables_v1.jsonl on the page image. Text tables: cell boxes; image tables: page crop beside the built grid."""
import sys,json
sys.path.insert(0,'out/tables_3b')
from lib import *
from PIL import ImageFont
W='out/tables_v1_work/figs'
T=[json.loads(l) for l in open('out/tables_v1.jsonl')]
F=ImageFont.load_default()
def text_fig(page,name):
    pg=PDF[page-1]; pm=pg.get_pixmap(dpi=100); im=Image.frombytes('RGB',(pm.width,pm.height),pm.samples); d=ImageDraw.Draw(im); s=100/72
    for t in [t for t in T if t['page']==page]:
        b=t['box']; d.rectangle([v*s for v in b],outline=(0,150,0),width=3)
        d.text((b[0]*s,b[1]*s-11),f"{t['region_id']} {t['n_rows']}x{t['n_cols']} hdr={t['header_rows']} {t['grid_source']} {t['verified']}",fill=(0,120,0))
        for c in t['cells']:
            if c['box']:
                x0,y0,x1,y1=[v*s for v in c['box']]; d.rectangle([x0,y0,x1,y1],outline=(220,0,0) if c['row']>=t['header_rows'] else (0,0,255),width=1); d.text((x0,y0),f"{c['row']},{c['col']}",fill=(0,0,255))
    im.save(f'{W}/{name}.png')
def image_fig(rid):
    t=next(t for t in T if t['region_id']==rid); pg=PDF[t['page']-1]; b=t['box']
    pm=pg.get_pixmap(dpi=130,clip=fitz.Rect(*b)); a=Image.frombytes('RGB',(pm.width,pm.height),pm.samples)
    nc,nr=t['n_cols'],t['n_rows']; cw=max(a.width,900)//nc; rh=max(a.height//nr,26)
    g=Image.new('RGB',(cw*nc+1,rh*nr+1),'white'); d=ImageDraw.Draw(g)
    for c in t['cells']:
        x,y=c['col']*cw,c['row']*rh; w,h=c['col_span']*cw,c['row_span']*rh
        d.rectangle([x,y,x+w,y+h],outline=(0,0,255))
        per=max(1,w//6); s=c['text']
        for i in range(min(len(s)//per+1,max(1,h//12))): d.text((x+3,y+2+12*i),s[i*per:(i+1)*per],fill='black')
    M=Image.new('RGB',(a.width+g.width+16,max(a.height,g.height)),(0,150,0)); M.paste(a,(0,0)); M.paste(g,(a.width+16,0)); M.save(f'{W}/image_{rid}.png')
    print(rid,t['page'],M.size)
for p in (56,80,115,116,322,340): text_fig(p,f'p{p}')
for r in (int(x) for x in sys.argv[1:]): image_fig(r)
from PIL import Image as I
ims=[I.open(f'{W}/p{p}.png') for p in (56,80,115,116,322,340)]
M=I.new('RGB',(ims[0].width*0+sum(i.width for i in ims[:3]),max(i.height for i in ims[:3])+max(i.height for i in ims[3:])),'white')
for row,y in ((ims[:3],0),(ims[3:],max(i.height for i in ims[:3]))):
    x=0
    for i in row: M.paste(i,(x,y)); x+=i.width
M.save(f'{W}/text_pages.png')
