"""ink inside raster images that back tables but outside the union of table region boxes"""
import json,pymupdf,numpy as np
M=list(map(json.loads,open('out/map_filled_v8.jsonl')))
C=list(map(json.loads,open('out/chunks_v7_256.jsonl')))
d=pymupdf.open('../data/source.pdf')
for p in (17,19,21,34,43,44,47,159,169,170,252,298,304,346,353,354,386,410,411,412,413,414,420,421,422,423,424,443,452):
    boxes=[g['box'] for c in C for g in c['regions'] if g['page']==p]
    for im in d[p-1].get_image_info():
        b=pymupdf.Rect(im['bbox'])&d[p-1].rect
        if b.width<40 or b.height<20: continue
        pix=d[p-1].get_pixmap(dpi=150,clip=b);a=np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width,pix.n)[:,:,:3].astype(int)
        ink=(a.min(2)<170);S=150/72
        for bx in boxes:
            x0,y0,x1,y1=(bx[0]-b.x0-2)*S,(bx[1]-b.y0-2)*S,(bx[2]-b.x0+2)*S,(bx[3]-b.y0+2)*S
            ink[max(int(y0),0):max(int(y1)+1,0),max(int(x0),0):max(int(x1)+1,0)]=False
        if ink.sum()>150:
            ys,xs=np.nonzero(ink);print(p,[round(v) for v in b],'outside ink px',int(ink.sum()),'pdf box',[round(b.x0+xs.min()/S),round(b.y0+ys.min()/S),round(b.x0+xs.max()/S),round(b.y0+ys.max()/S)])
