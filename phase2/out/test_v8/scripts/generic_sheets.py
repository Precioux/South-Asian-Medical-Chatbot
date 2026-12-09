import json,pymupdf
from PIL import Image,ImageDraw
M={json.loads(l)['region_id']:json.loads(l) for l in open('out/map_filled_v8.jsonl')}
C=[json.loads(l) for l in open('out/chunks_v6_256.jsonl')]
g=[c['figure_id'] for c in C if c['type']=='figure' and 'generic_caption' in c['flags'] and c['flags'][0]!='figure_class:other']
pages=sorted({M[i]['page'] for i in g}); d=pymupdf.open('../data/source.pdf'); S=0.95
ims=[]
for p in pages:
    pix=d[p-1].get_pixmap(matrix=pymupdf.Matrix(S,S)); im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples); dr=ImageDraw.Draw(im)
    for i in g:
        r=M[i]
        if r['page']==p: dr.rectangle([r['l']*S,r['t']*S,r['r']*S,r['b']*S],outline='red',width=2); dr.text((r['l']*S+3,r['t']*S+3),str(i),fill='red')
    dr.text((8,8),f'PDF p{p}',fill='red'); ims.append(im)
for k in range(0,len(ims),4):
    sub=ims[k:k+4]; sh=Image.new('RGB',(sum(i.width for i in sub),max(i.height for i in sub)),'white'); x=0
    for i in sub: sh.paste(i,(x,0)); ImageDraw.Draw(sh).line([(x,0),(x,sh.height)],fill='black'); x+=i.width
    sh.save(f'out/test_v8/figs/generic_{k//4:02d}.png')
print(len(g),len(pages),(len(ims)+3)//4,pages)
