"""Pictures: chevron (> or <) with a short bar under it, found in the 350-dpi render; plus figures whose text has < or >."""
import json,collections,csv
import numpy as np, pymupdf
from scipy import ndimage
from PIL import Image,ImageDraw,ImageFont
W='out/fix_v7_work'; doc=pymupdf.open('../data/source.pdf')
F=[json.loads(l) for l in open('out/figures_v1.jsonl')]
S=350/72
def tmpl(ch):
    out=[]
    for fn in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',None):
        try: f=ImageFont.truetype(fn,80) if fn else ImageFont.load_default(size=80)
        except OSError: continue
        im=Image.new('L',(160,160),0); ImageDraw.Draw(im).text((30,20),ch,font=f,fill=255)
        im=im.crop(im.getbbox()).resize((20,20)); out.append(np.array(im)>90)
    # drawn chevron
    im=Image.new('L',(40,40),0); d=ImageDraw.Draw(im); pts=[(2,2),(37,20),(2,37)] if ch=='>' else [(37,2),(2,20),(37,37)]; d.line(pts,fill=255,width=6)
    out.append(np.array(im.crop(im.getbbox()).resize((20,20)))>90)
    return out
T={c:tmpl(c) for c in '<>'}
def score(m):
    a=np.array(Image.fromarray((m*255).astype(np.uint8)).resize((20,20)))>90
    return max(((a&t).sum()/max((a|t).sum(),1),c) for c in T for t in T[c])
res=[]
for o in F:
    p=o['page']; r=pymupdf.Rect(o['l'],o['t'],o['r'],o['b'])&doc[p-1].rect
    if r.is_empty: continue
    pm=doc[p-1].get_pixmap(matrix=pymupdf.Matrix(S,S),clip=r,colorspace=pymupdf.csGRAY)
    g=np.frombuffer(pm.samples,np.uint8).reshape(pm.height,pm.stride)[:,:pm.width]
    found=[]
    for ink in (g<140, g>200):            # dark text, and light text on dark boxes
        lab,n=ndimage.label(ink,structure=np.ones((3,3)))
        obj=ndimage.find_objects(lab)
        C=[(s[1].start,s[0].start,s[1].stop,s[0].stop,i+1) for i,s in enumerate(obj)]
        small=[c for c in C if 5<=c[2]-c[0]<=70 and c[3]-c[1]<=80]
        for x0,y0,x1,y1,i in small:
            w,h=x1-x0,y1-y0
            if not (h<=max(7,w*0.3) and w/h>=2.8 and (lab[y0:y1,x0:x1]==i).mean()>0.55): continue
            for a0,b0,a1,b1,j in small:
                cw,chh=a1-a0,b1-b0
                if j==i or not(9<=chh and 7<=cw and 0.6<=cw/w<=1.6 and 0.55<=chh/cw<=1.9): continue
                if not(-3<=y0-b1<=0.55*w and min(a1,x1)-max(a0,x0)>=0.55*w): continue
                sc,c=score(lab[b0:b1,a0:a1]==j)
                if sc>=0.42: found.append((c,round(float(sc),2),[round(r.x0+min(a0,x0)/S,1),round(r.y0+b0/S,1),round(r.x0+max(a1,x1)/S,1),round(r.y0+y1/S,1)]))
    txt=(o.get('text_inside') or '')+'\n'+(o.get('ocr_text') or '')
    cnt={c:txt.count(c) for c in '<>≤≥'}
    uniq=[]
    for f in sorted(found,key=lambda f:-f[1]):
        if not any(abs(f[2][0]-u[2][0])<3 and abs(f[2][1]-u[2][1])<3 for u in uniq): uniq.append(f)
    res.append(dict(page=p,region_id=o['region_id'],figure_class=o['figure_class'],candidates=uniq,text_counts=cnt))
json.dump(res,open(f'{W}/figsearch.json','w'))
hit=[x for x in res if x['candidates']]
print('pictures',len(res),'with shape candidates',len(hit),'candidates',sum(len(x['candidates']) for x in hit))
print('pictures whose OCR/text has < > <= >=',sum(any(x['text_counts'].values()) for x in res))
# contact sheets of every candidate
tiles=[]
for x in sorted(hit,key=lambda x:(x['page'],x['region_id'])):
    for k,(c,sc,b) in enumerate(x['candidates']):
        pm=doc[x['page']-1].get_pixmap(matrix=pymupdf.Matrix(7,7),clip=pymupdf.Rect(b[0]-18,b[1]-4,b[2]+28,b[3]+4))
        t=Image.frombytes('RGB',(pm.width,pm.height),pm.samples); t.thumbnail((380,130))
        tl=Image.new('RGB',(390,150),'white'); tl.paste(t,(4,18)); d=ImageDraw.Draw(tl); d.text((3,3),f"#{len(tiles)} p{x['page']} r{x['region_id']} {c} {sc}",fill='red'); d.rectangle([0,0,389,149],outline='gray')
        tiles.append((tl,x['page'],x['region_id'],c,sc,b))
for n in range(0,len(tiles),40):
    sh=Image.new('RGB',(390*4,150*10),'white')
    for k,t in enumerate(tiles[n:n+40]): sh.paste(t[0],((k%4)*390,(k//4)*150))
    sh.save(f'{W}/figs/figcand_{n//40}.png')
json.dump([t[1:] for t in tiles],open(f'{W}/figcand.json','w'))
print('tiles',len(tiles),'sheets',(len(tiles)+39)//40)
