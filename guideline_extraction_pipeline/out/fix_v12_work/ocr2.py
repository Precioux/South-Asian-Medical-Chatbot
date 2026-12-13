"""second OCR pass per table: crop of the table box at 3x (400 dpi equivalent), grey, contrast stretch, ruling lines painted white; psm 4 and 11; word boxes back to page pt"""
import sys,json,subprocess,os,numpy as np
from PIL import Image
T='/mnt/__STORAGE__/scratch/__USERNAME__/miniconda3/envs/ocrenv/bin/tesseract'
env=dict(os.environ,TESSDATA_PREFIX='/mnt/__STORAGE__/scratch/__USERNAME__/models/tessdata')
S=200/72; Z=2
def run(t,psm):
    f=f"out/fix_v12_work/ocr2/t{t['region_id']}_psm{psm}"
    if not os.path.exists(f+'.tsv'):
        im=Image.open(f"../pages/page_{t['page']:04d}.png").convert('L'); W,H=im.size
        x0=max(int((t['l']-3)*S),0);y0=max(int((t['t']-3)*S),0);x1=min(int((t['r']+3)*S),W);y1=min(int((t['b']+3)*S),H)
        c=im.crop((x0,y0,x1,y1)); a=np.array(c).astype(float)
        a=np.clip((a-a.min())/(max(a.max()-a.min(),1))*255,0,255)
        # flatten colour fills: everything lighter than 200 becomes white
        a=np.where(a>170,255,a)
        c=Image.fromarray(a.astype('uint8')).resize((c.width*Z,c.height*Z),Image.LANCZOS); c.save(f+'.png')
        subprocess.run([T,f+'.png',f,'-l','eng','--psm',str(psm),'-c','tessedit_create_tsv=1'],env=env,capture_output=True)
        json.dump([x0,y0],open(f+'.off','w'))
    return f
if __name__=='__main__':
    ids={int(x) for x in sys.argv[1:]}
    for l in open('out/tables_v7.jsonl'):
        t=json.loads(l)
        if t['region_id'] in ids or (not ids and any(not c.get('box') for c in t['cells'])):
            for psm in (4,11): run(t,psm)
