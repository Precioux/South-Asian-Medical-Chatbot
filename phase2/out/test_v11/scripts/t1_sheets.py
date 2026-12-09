import json,pymupdf
from PIL import Image,ImageDraw,ImageFont
L=lambda p:[json.loads(l) for l in open(p,encoding='utf-8')]
M={r['region_id']:r for r in L('out/map_filled_v8.jsonl')}
C=L('out/chunks_v9_256.jsonl')
tids=sorted({c['table_id'] for c in C if c['type']=='table'})
pages=sorted({M[t]['page'] for t in tids})
doc=pymupdf.open('../data/source.pdf')
font=ImageFont.load_default(size=18)
def page_im(p,W=800):
    pg=doc[p-1]; s=W/pg.rect.width
    pix=pg.get_pixmap(matrix=pymupdf.Matrix(s,s)); im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples); d=ImageDraw.Draw(im)
    for t in tids:
        r=M[t]
        if r['page']!=p: continue
        d.rectangle([r['l']*s,r['t']*s,r['r']*s,r['b']*s],outline='red',width=2)
        d.rectangle([r['r']*s-62,r['t']*s,r['r']*s,r['t']*s+20],fill='yellow'); d.text((r['r']*s-60,r['t']*s),str(t),fill='black',font=font)
    d.text((5,2),f'PDF {p}',fill='red',font=font)
    return im
for k in range(0,len(pages),2):
    ims=[page_im(p) for p in pages[k:k+2]]
    S=Image.new('RGB',(1610,max(i.height for i in ims)),'black'); x=0
    for im in ims: S.paste(im,(x,0)); x+=810
    S.save(f'out/test_v11/figs/t1_{k//2:02d}.png')
    print(k//2,pages[k:k+2])
