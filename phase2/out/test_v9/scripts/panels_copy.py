"""p165 panels (regions 3247, 3248): WebP crops -> out/test_v9/repro/panels/webp/, Tesseract text per column -> ocr_p165/<rid>.txt.  Run from phase2/ (senv)."""
import json,subprocess,os,io,pymupdf
from PIL import Image
T='/mnt/__STORAGE__/scratch/__USERNAME__/miniconda3/envs/ocrenv/bin/tesseract'
env=dict(os.environ,TESSDATA_PREFIX='/mnt/__STORAGE__/scratch/__USERNAME__/models/tessdata')
M={r['region_id']:r for r in map(json.loads,open('out/map_filled_v8.jsonl'))}
d=pymupdf.open('../data/source.pdf')
for rid in (3247,3248):
    r=M[rid]
    pix=d[r['page']-1].get_pixmap(dpi=200,clip=pymupdf.Rect(r['l'],r['t'],r['r'],r['b']))
    im=Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGB'); im.save(f'out/test_v9/repro/panels/webp/{rid}.webp',quality=80)
    big=Image.open(io.BytesIO(d[r['page']-1].get_pixmap(dpi=300,clip=pymupdf.Rect(r['l']+3,r['t']+3,r['r']-3,r['b']-3)).tobytes('png'))).convert('L')
    out=[]
    for k,box in enumerate(((0,0,big.width//2,big.height),(big.width//2,0,big.width,big.height))):
        p=f'out/test_v9/repro/panels/ocr_p165/{rid}_{k}.png'; big.crop(box).save(p)
        out.append(subprocess.run([T,p,'stdout','-l','eng','--psm','4'],env=env,capture_output=True,text=True,check=True).stdout)
    open(f'out/test_v9/repro/panels/ocr_p165/{rid}.txt','w').write('\n'.join(out))
