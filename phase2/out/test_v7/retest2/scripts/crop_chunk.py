import json,sys,pymupdf
from PIL import Image,ImageDraw
C={json.loads(l)['chunk_id']:json.loads(l) for l in open('out/chunks_v5_256.jsonl')}
doc=pymupdf.open('../data/source.pdf')
for cid in sys.argv[1:]:
    c=C[cid]; pages=sorted({g['page'] for g in c['regions']})
    for p in pages[:2]:
        rs=[g for g in c['regions'] if g['page']==p]
        l=min(g['box'][0] for g in rs); t=min(g['box'][1] for g in rs); r=max(g['box'][2] for g in rs); b=max(g['box'][3] for g in rs)
        S=1.6; pad=10; clip=pymupdf.Rect(max(0,l-pad),max(0,t-pad),min(595,r+pad),min(842,b+pad))
        pix=doc[p-1].get_pixmap(matrix=pymupdf.Matrix(S,S),clip=clip); im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
        im.save(f'out/test_v7/retest2/judge/{cid}_p{p}.png'); print(cid,p,im.size,c['parts'],c['printed_pages'],[ (g['region_id'],g['box']) for g in rs][:4])
