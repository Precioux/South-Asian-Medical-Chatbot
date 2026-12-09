import pymupdf,json,sys,collections,random
from PIL import Image,ImageDraw
R=[json.loads(l) for l in open('out/map_filled_v7.jsonl')]
bp=collections.defaultdict(list)
for r in R: bp[r['page']].append(r)
doc=pymupdf.open('../data/source.pdf')
COL={'table':'red','picture':'blue','section_header':'green','caption':'magenta','list_item':'orange','text':'gray','page_footer':'brown'}
def draw(p,S=1.4,out=None):
    pg=doc[p-1]; pix=pg.get_pixmap(matrix=pymupdf.Matrix(S,S)); im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples); d=ImageDraw.Draw(im)
    for r in sorted(bp[p],key=lambda r:r['order']):
        c=COL.get(r['type'],'black')
        d.rectangle([r['l']*S,r['t']*S,r['r']*S,r['b']*S],outline=c,width=2 if r['type'] in('table','picture') else 1)
        d.text((r['l']*S+2,r['t']*S+1),f"{r['region_id']}",fill=c)
        for cc in r.get('cells') or []:
            if cc['box']: b=cc['box']; d.rectangle([b[0]*S,b[1]*S,b[2]*S,b[3]*S],outline='red')
    im.save(out or f'out/test_v7/retest/figs/p{p}.png')
if __name__=='__main__':
    for p in map(int,sys.argv[1:]): draw(p)
