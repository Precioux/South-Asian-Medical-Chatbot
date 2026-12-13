"""Contact sheets of the pages listed in an ink.py result: uncovered areas red, boxes of chunk regions green.  usage: ink_draw.py ink.json outprefix"""
import json,sys,pymupdf
from PIL import Image,ImageDraw
J=json.load(open(sys.argv[1])); C=[json.loads(l) for l in open('out/chunks_v6_256.jsonl')]; d=pymupdf.open('../data/source.pdf')
pages=sorted({a['page'] for a in J['areas']}); tiles=[]
for p in pages:
    im=Image.open(f'../pages/page_{p:04d}.png').convert('RGB'); s=im.width/d[p-1].rect.width; dr=ImageDraw.Draw(im)
    for c in C:
        for e in c['regions']:
            if e['page']==p: dr.rectangle([v*s for v in e['box']],outline=(0,170,0),width=3)
    for a in J['areas']:
        if a['page']==p: dr.rectangle([v*s for v in a['box']],outline=(230,0,0),width=8)
    im.thumbnail((600,850)); ImageDraw.Draw(im).rectangle([0,0,60,16],fill=(255,255,0)); ImageDraw.Draw(im).text((4,3),f'p{p}',fill=(0,0,0)); tiles.append(im)
for k in range(0,len(tiles),8):
    o=Image.new('RGB',(2400,1700),(90,90,90))
    for i,t in enumerate(tiles[k:k+8]): o.paste(t,((i%4)*600,(i//4)*850))
    o.save(f'{sys.argv[2]}{k//8}.png')
print(len(tiles),'pages',(len(tiles)+7)//8,'sheets')
