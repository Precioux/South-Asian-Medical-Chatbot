"""side by side: page crop | grid rebuilt from the map's cells. usage: t07c_render.py ids... (writes figs/tab_<id>.png)"""
import sys,textwrap,random
from lib import *
from PIL import Image,ImageDraw,ImageFont
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13) if __import__('os').path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf') else ImageFont.load_default(size=13)
def grid(t,W=760):
    nc,nr=t['n_cols'],t['n_rows']
    L=[1]*nc
    for c in t['cells']:
        if c['col_span']==1: L[c['col']]=max(L[c['col']],min(len(c['text']),60))
    L=[max(l,6) for l in L]; cw=[int(W*l/sum(L)) for l in L]
    xs=[0]
    for w in cw: xs.append(xs[-1]+w)
    wrap={}; rh=[18]*nr
    for k,c in enumerate(t['cells']):
        w=xs[min(nc,c['col']+c['col_span'])]-xs[c['col']]
        lines=[]; cur=''
        for tok in c['text'].split():
            if F.getlength((cur+' '+tok).strip())>w-8 and cur: lines.append(cur); cur=tok
            else: cur=(cur+' '+tok).strip()
        lines.append(cur); wrap[k]=lines
        if c['row_span']==1: rh[c['row']]=max(rh[c['row']],16*len(lines)+4)
    ys=[0]
    for h in rh: ys.append(ys[-1]+h)
    im=Image.new('RGB',(xs[-1]+2,ys[-1]+2),'white'); d=ImageDraw.Draw(im)
    for k,c in enumerate(t['cells']):
        x0,y0=xs[c['col']],ys[c['row']]; x1=xs[min(nc,c['col']+c['col_span'])]; y1=ys[min(nr,c['row']+c['row_span'])]
        if c['row']<t['header_rows']: d.rectangle([x0,y0,x1,y1],fill=(215,215,230))
        d.rectangle([x0,y0,x1,y1],outline='black')
        for j,l in enumerate(wrap[k]): d.text((x0+4,y0+2+16*j),l,fill='black',font=F)
    return im
def pair(i):
    t=ID[i]; p=t['page']; s=1.6
    page=DOC[p-1].render(scale=s).to_pil().convert('RGB'); b=t['grid_box']
    W,H=DOC[p-1].get_size()
    a=page.crop((int(max(0,min(b[0],t['l'])-12)*s),int(max(0,b[1]-16)*s),int(min(W,max(b[2],t['r'])+12)*s),int(min(H,b[3]+16)*s)))
    if a.width>760: a=a.resize((760,int(a.height*760/a.width)))
    g=grid(t)
    im=Image.new('RGB',(a.width+g.width+20,max(a.height,g.height)+22),(255,255,255)); d=ImageDraw.Draw(im)
    d.rectangle([0,0,im.width,20],fill='yellow'); d.text((4,2),f"p{p} table {i} {t['n_rows']}x{t['n_cols']} header_rows={t['header_rows']} verified={t['verified']}",fill='black',font=F)
    im.paste(a,(0,22)); d.line([a.width+9,22,a.width+9,im.height],fill='red',width=3); im.paste(g,(a.width+20,22))
    return im
def stack(ids,name):
    ims=[pair(i) for i in ids]
    W=max(i.width for i in ims); H=sum(i.height+8 for i in ims)
    s=Image.new('RGB',(W,H),(255,0,0)); y=0
    for i in ims: s.paste(i,(0,y)); y+=i.height+8
    s.save(f'{T}/figs/{name}.png'); return s.size
if __name__=='__main__':
    auto=[r['region_id'] for r in R if r['type']=='table' and r['verified']=='auto']
    S=random.Random(20261209).sample(auto,15)
    print('auto',len(auto),'sample',[(ID[i]['page'],i) for i in S])
    json.dump(S,open(f'{T}/t07_sample15.json','w'))
    S=sorted(S,key=lambda i:ID[i]['page'])
    for k in range(0,15,3): print(stack(S[k:k+3],f'tab15_{k//3}'))
    rest=sorted([i for i in auto if i not in S],key=lambda i:ID[i]['page'])
    # pack the rest into sheets of bounded height
    sheet=[];h=0;n=0;meta=[]
    for i in rest:
        ph=pair(i).height
        if sheet and (h+ph>1900): stack(sheet,f'tabrest_{n}'); meta.append([(ID[j]['page'],j) for j in sheet]); n+=1; sheet=[];h=0
        sheet.append(i); h+=ph+8
    stack(sheet,f'tabrest_{n}'); meta.append([(ID[j]['page'],j) for j in sheet])
    print('rest sheets',n+1); print(meta)
