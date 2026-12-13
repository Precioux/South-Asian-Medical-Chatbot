import json,collections,pymupdf,io
from PIL import Image,ImageDraw
F=json.load(open('out/test_v9/ink.json'));doc=pymupdf.open('../data/source.pdf')
C=list(map(json.loads,open('out/chunks_v7_256.jsonl')))
by=collections.defaultdict(list)
for p,b,px in F: by[p].append(b)
for p,v in by.items(): print(p,v)
pages=sorted(by);
for k in range(0,len(pages),8):
    sh=Image.new('RGB',(2000,1420),'white')
    for j,p in enumerate(pages[k:k+8]):
        im=Image.open(io.BytesIO(doc[p-1].get_pixmap(dpi=100).tobytes('png'))).convert('RGB');S=100/72
        d=ImageDraw.Draw(im)
        for c in C:
            for g in c['regions']:
                if g['page']==p: d.rectangle([v*S for v in g['box']],outline=(0,160,0),width=1)
        for b in by[p]: d.rectangle([b[0]*S-2,b[1]*S-2,b[2]*S+2,b[3]*S+2],outline='red',width=4)
        d.rectangle([0,0,70,18],fill='yellow');d.text((4,4),f'p{p}',fill='black')
        im.thumbnail((500,710)); sh.paste(im,((j%4)*500,(j//4)*710))
    sh.save(f'out/test_v9/figs/ink_{k//8}.png')
