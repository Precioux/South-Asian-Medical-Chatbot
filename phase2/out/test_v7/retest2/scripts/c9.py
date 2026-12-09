import json,random,pymupdf
from PIL import Image,ImageDraw
C=list(map(json.loads,open('out/chunks_v5_256.jsonl')))
doc=pymupdf.open('../data/source.pdf')
random.seed(20261208)
pick={t:random.sample([c for c in C if c['type']==t],10) for t in ('text','table','figure')}
def crop(c):
    p=c['regions'][0]['page'] if c['regions'] else c['pdf_pages'][0]
    rs=[g for g in c['regions'] if g['page']==p]
    l=min(g['box'][0] for g in rs); t=min(g['box'][1] for g in rs); r=max(g['box'][2] for g in rs); b=max(g['box'][3] for g in rs)
    S=1.3; pad=8
    clip=pymupdf.Rect(max(0,l-pad),max(0,t-pad),min(595,r+pad),min(842,b+pad))
    if clip.height>650: clip.y1=clip.y0+650
    pix=doc[p-1].get_pixmap(matrix=pymupdf.Matrix(S,S),clip=clip); im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples); d=ImageDraw.Draw(im)
    for g in rs:
        b_=g['box']; col='blue' if g.get('overlap_only') else ('green' if g.get('role')=='caption' else 'red')
        d.rectangle([(b_[0]-clip.x0)*S,(b_[1]-clip.y0)*S,(b_[2]-clip.x0)*S,(b_[3]-clip.y0)*S],outline=col,width=2)
    im.thumbnail((560,760)); return im,p
for k in range(10):
    sh=Image.new('RGB',(1700,780),'white'); d=ImageDraw.Draw(sh)
    for j,t in enumerate(('text','table','figure')):
        c=pick[t][k]; im,p=crop(c); sh.paste(im,(j*570,16)); d.text((j*570+2,2),f"{t} {c['chunk_id']} p{p}",fill='black')
    sh.save(f'out/test_v7/retest2/figs/c9_{k}.png')
    for t in ('text','table','figure'):
        c=pick[t][k]; print(f"### {k} {t} {c['chunk_id']} pages {c['pdf_pages']} nreg {len(c['regions'])} verified {c['verified']}\n{c['text'][:420]}\n")
