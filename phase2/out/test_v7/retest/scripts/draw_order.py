import sys,json,pypdfium2 as pdfium
from PIL import ImageDraw
R=[json.loads(l) for l in open('out/map_filled_v7.jsonl')]
D=pdfium.PdfDocument('../data/source.pdf')
for p in map(int,sys.argv[1:]):
    s=1.6; im=D[p-1].render(scale=s).to_pil().convert('RGB'); d=ImageDraw.Draw(im)
    for r in sorted([r for r in R if r['page']==p and r['type']!='page_footer' and not r.get('parent_id')],key=lambda r:r['order']):
        d.rectangle([r['l']*s,r['t']*s,r['r']*s,r['b']*s],outline=(255,0,0) if r['type']!='picture' else (0,0,255))
        d.text((r['l']*s+2,r['t']*s+1),str(r['order']),fill=(200,0,0))
    im.save(f'out/test_v7/retest/order_p{p}.png')
