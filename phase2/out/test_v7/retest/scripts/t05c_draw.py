import json,sys,pymupdf
from PIL import Image,ImageDraw
T={json.loads(l)['region_id']:json.loads(l) for l in open('out/tables_v8.jsonl')}
doc=pymupdf.open('../data/source.pdf')
C={'ruled_lines':'green','ocr_words':'red','row_col_lines':'blue'}
for rid in map(int,sys.argv[1:]):
    t=T[rid]; S=2.2 if (t['r']-t['l'])<420 else 1.8
    pg=doc[t['page']-1]; clip=pymupdf.Rect(t['l']-4,t['t']-4,t['r']+4,t['b']+4)
    pix=pg.get_pixmap(matrix=pymupdf.Matrix(S,S),clip=clip); im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples); d=ImageDraw.Draw(im)
    for c in t['cells']:
        if c.get('box_source'):
            b=c['box']; x0,y0,x1,y1=[(b[0]-clip.x0)*S,(b[1]-clip.y0)*S,(b[2]-clip.x0)*S,(b[3]-clip.y0)*S]
            d.rectangle([x0,y0,x1,y1],outline=C[c['box_source']],width=1); d.text((x0+1,y0),f"{c['row']},{c['col']}",fill=C[c['box_source']])
    im.save(f'out/test_v7/retest/boxes/t{rid}_p{t["page"]}.png'); print(rid,t['page'],im.size)
