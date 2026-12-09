"""draw chunk boxes on pages (senv, no transformers): draw.py PAGE..."""
import sys,json,colorsys,pymupdf as fitz
from PIL import Image,ImageDraw
C=[json.loads(l) for l in open('out/chunks_v2_256.jsonl')]; pdf=fitz.open('../data/source.pdf')
for p in map(int,sys.argv[1:]):
    pg=pdf[p-1]; z=1.6; pm=pg.get_pixmap(matrix=fitz.Matrix(z,z)); im=Image.frombytes('RGB',(pm.width,pm.height),pm.samples).convert('RGBA')
    ov=Image.new('RGBA',im.size,(0,0,0,0)); d=ImageDraw.Draw(ov); cs=[c for c in C if p in c['pdf_pages']]
    legend=[]
    for k,c in enumerate(cs):
        col=tuple(int(255*v) for v in colorsys.hsv_to_rgb((k*0.137)%1,0.9,0.85)); legend.append((c['chunk_id'],c['type'],col))
        for r in c['regions']:
            if r['page']!=p: continue
            b=[v*z for v in r['box']]; off=(k%4)*1.5
            fill=col+(40,) if not r.get('overlap_only') else col+(15,)
            d.rectangle([b[0]-off,b[1]-off,b[2]+off,b[3]+off],outline=col+(255,),width=2,fill=fill)
            d.text((b[0]+2,b[1]+1),c['chunk_id'].split('_')[-1]+('T' if c['type']=='table' else 'F' if c['type']=='figure' else ''),fill=col+(255,))
    out=Image.alpha_composite(im,ov).convert('RGB'); d2=ImageDraw.Draw(out)
    for k,(cid,t,col) in enumerate(legend): d2.text((5,5+11*k),f"{cid} ({t})",fill=col)
    out.save(f'out/chunk_v2_work/figs/p{p}.png'); print(p,len(cs),'chunks')
