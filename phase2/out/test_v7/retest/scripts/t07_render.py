import json,pymupdf,textwrap,sys,random
from PIL import Image,ImageDraw,ImageFont
doc=pymupdf.open('../data/source.pdf')
T={json.loads(l)['region_id']:json.loads(l) for l in open('out/tables_v8.jsonl')}
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13) if __import__('os').path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf') else ImageFont.load_default()
def render(rid):
    t=T[rid]; pg=doc[t['page']-1]; S=1.5
    l,tp,r,b=t.get('grid_box') or t['box'] if False else (t['box'])
    gb=t.get('grid_box')
    pr=pymupdf.Rect(max(0,l-5),max(0,tp-5),min(pg.rect.width,r+5),min(pg.rect.height,b+5))
    pix=pg.get_pixmap(matrix=pymupdf.Matrix(S,S),clip=pr); a=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
    W=max(a.width,900)
    nr,nc=t['n_rows'],t['n_cols']
    colw=W//nc
    # row heights by wrapped text
    heights=[0]*nr; 
    wrap=lambda s,w:textwrap.wrap(s or '',max(6,w//8)) or ['']
    for c in t['cells']:
        w=colw*c['col_span']; h=15*len(wrap(c['text'],w))+4
        heights[c['row']]=max(heights[c['row']],h/c['row_span'])
    H=int(sum(heights))+4
    g=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(g)
    ys=[2]; 
    for h in heights: ys.append(ys[-1]+h)
    for c in t['cells']:
        x0=c['col']*colw; x1=(c['col']+c['col_span'])*colw; y0=ys[c['row']]; y1=ys[c['row']+c['row_span']]
        d.rectangle([x0,y0,x1,y1],outline='red' if c['row']<t['header_rows'] else 'black')
        for i,ln in enumerate(wrap(c['text'],x1-x0)): d.text((x0+3,y0+2+15*i),ln,fill='black',font=font)
    out=Image.new('RGB',(W,a.height+H+20),'lightyellow'); out.paste(a,(0,0)); out.paste(g,(0,a.height+20))
    sc=min(1,2000/out.height) 
    if sc<1: out=out.resize((int(out.width*sc),int(out.height*sc)))
    out.save(f'out/test_v7/retest/tables/t{rid}_p{t["page"]}.png'); return t['page'],out.size
if __name__=='__main__':
    for rid in map(int,sys.argv[1:]): print(rid,render(rid))
