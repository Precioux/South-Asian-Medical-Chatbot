"""p296: cell boxes on the page. p410/414/424 (image tables, no cell boxes): page with the table box next to the built grid."""
import json,pymupdf
from PIL import Image,ImageDraw,ImageFont
D=pymupdf.open('../data/source.pdf'); W='out/tables_v2_work/figs'
T=[json.loads(l) for l in open('out/tables_v2.jsonl')]
F=ImageFont.truetype(next(p for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',__import__('matplotlib').get_data_path()+'/fonts/ttf/DejaVuSans.ttf') if __import__('os').path.exists(p)),11)
def page(p,dpi):
    pm=D[p-1].get_pixmap(dpi=dpi); return Image.frombytes('RGB',(pm.width,pm.height),pm.samples),dpi/72
for p in (410,414,424):
    im,s=page(p,110); d=ImageDraw.Draw(im); ts=[t for t in T if t['page']==p]
    for t in ts:
        d.rectangle([v*s for v in t['box']],outline=(0,160,0),width=3); d.text((t['box'][0]*s,t['box'][1]*s-14),f"{t['region_id']} {t['n_rows']}x{t['n_cols']} from {t['continues_from']} to {t['continues_to']}",fill=(0,110,0),font=F)
    t=next(t for t in ts if t['source']=='table_from_picture'); cw=[90,640,40,40]; X=[sum(cw[:i]) for i in range(5)]
    g=Image.new('RGB',(X[4]+1,im.height),'white'); d=ImageDraw.Draw(g); rh=min(30,(im.height-1)//t['n_rows'])
    for c in t['cells']:
        x0,x1=X[c['col']],X[c['col']+c['col_span']]; y0,y1=c['row']*rh,(c['row']+c['row_span'])*rh
        d.rectangle([x0,y0,x1,y1],outline=(0,0,255))
        lines=['']
        for w in c['text'].split():
            n=(lines[-1]+' '+w).strip()
            if d.textlength(n,font=F)<=x1-x0-6: lines[-1]=n
            else: lines.append(w)
        for i,l in enumerate(lines[:max(1,(y1-y0)//12)]): d.text((x0+3,y0+2+12*i),l,fill='black',font=F)
    M=Image.new('RGB',(im.width+g.width+12,im.height),(0,150,0)); M.paste(im,(0,0)); M.paste(g,(im.width+12,0)); M.save(f'{W}/p{p}.png')
im,s=page(296,130); d=ImageDraw.Draw(im); t=next(t for t in T if t['region_id']==6041)
for c in t['cells']:
    d.rectangle([v*s for v in c['box']],outline=(220,0,0)); d.text((c['box'][2]*s-30,c['box'][1]*s),f"{c['row']},{c['col']}",fill=(0,0,255),font=F)
d.rectangle([v*s for v in t['box']],outline=(0,160,0),width=2)
im.crop((0,int(560*s),im.width,int(800*s))).save(f'{W}/p296.png')
