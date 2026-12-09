import json,sys,pymupdf
from PIL import Image,ImageDraw,ImageFont
M={json.loads(l)['region_id']:json.loads(l) for l in open('out/map_filled_v8.jsonl')}
d=pymupdf.open('../data/source.pdf')
def page(p,S=1.1):
    pg=d[p-1]; pix=pg.get_pixmap(matrix=pymupdf.Matrix(S,S)); im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples); dr=ImageDraw.Draw(im)
    for r in M.values():
        if r['page']!=p: continue
        if r['type']=='picture':
            dr.rectangle([r['l']*S,r['t']*S,r['r']*S,r['b']*S],outline='red',width=2); dr.text((r['l']*S+3,r['t']*S+3),str(r['region_id']),fill='red')
    for r in M.values():
        if r['type']=='picture':
            for x in r.get('title_region_ids') or []:
                if M[x]['page']==p:
                    q=M[x]; dr.rectangle([q['l']*S,q['t']*S,q['r']*S,q['b']*S],outline='blue',width=2); dr.text((q['r']*S+3,q['t']*S),str(x),fill='blue')
    dr.text((8,8),f'PDF p{p}',fill='red'); return im
def sheet(ps,name):
    ims=[page(p) for p in ps]; sh=Image.new('RGB',(sum(i.width for i in ims),max(i.height for i in ims)),'white'); x=0
    for i in ims: sh.paste(i,(x,0)); x+=i.width
    sh.save(f'out/test_v8/figs/{name}.png'); print(name,sh.size)
for a in sys.argv[1:]:
    ps=[int(x) for x in a.split(',')]; sheet(ps,'c16_'+'_'.join(map(str,ps)))
