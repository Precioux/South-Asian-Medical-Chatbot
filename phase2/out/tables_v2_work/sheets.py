"""All picture regions of page_text_v5 as contact sheets for classification."""
import json,pymupdf
from PIL import Image,ImageDraw
D=pymupdf.open('../data/source.pdf'); W='out/tables_v2_work'
R=[json.loads(l) for l in open('out/page_text_v5.jsonl')]
P=[r for r in R if r['type'] in ('picture','page_background')]
tiles=[]; meta=[]
for r in P:
    b=[r['l'],r['t'],r['r'],r['b']]; pg=D[r['page']-1]; w,h=b[2]-b[0],b[3]-b[1]
    clip=pymupdf.Rect(*b)&pg.rect
    meta.append(dict(region_id=r['region_id'],page=r['page'],box=b,source=r.get('source'),words=r.get('words_inside') or 0,parent_id=r.get('parent_id')))
    im=Image.new('RGB',(310,285),'white')
    if clip.width>1 and clip.height>1:
        z=min(300/clip.width,260/clip.height,4)
        pm=pg.get_pixmap(matrix=pymupdf.Matrix(z,z),clip=clip); im.paste(Image.frombytes('RGB',(pm.width,pm.height),pm.samples),(5,20))
    d=ImageDraw.Draw(im); d.rectangle([0,0,309,284],outline=(255,0,0)); d.text((5,4),f"#{len(tiles)} p{r['page']} {r['region_id']} {w:.0f}x{h:.0f}",fill=(0,0,255)); tiles.append(im)
for k in range(0,len(tiles),30):
    M=Image.new('RGB',(1860,1425),'gray')
    for i,t in enumerate(tiles[k:k+30]): M.paste(t,(310*(i%6),285*(i//6)))
    M.save(f'{W}/figs/sheet_{k//30}.png')
json.dump(meta,open(W+'/pictures.json','w'))
print(len(P),'pictures',(len(P)+29)//30,'sheets; with words',[(m['page'],m['region_id'],m['words']) for m in meta if m['words']])
