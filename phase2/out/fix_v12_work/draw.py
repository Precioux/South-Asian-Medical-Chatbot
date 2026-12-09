import json,sys
sys.path.insert(0,'out/fix_v12_work')
from boxes2 import locate as process
from PIL import Image,ImageDraw
S=200/72
want=int(sys.argv[1])
for l in open('out/tables_v7.jsonl'):
    t=json.loads(l)
    if t['region_id']==want:
        o,st=process(t); im=Image.open(f"../pages/page_{t['page']:04d}.png").convert('RGB'); d=ImageDraw.Draw(im)
        for k,(b,s) in o.items(): d.rectangle([v*S for v in b],outline=(255,0,0) if s=='ocr_words' else (0,0,255),width=2)
        im.crop((int((t['l']-10)*S),int((t['t']-10)*S),int((t['r']+10)*S),int((t['b']+10)*S))).save(f'out/fix_v12_work/draw_{want}.png'); print(st)
