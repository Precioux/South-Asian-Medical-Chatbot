import json,random
from PIL import Image,ImageDraw
ch=json.load(open('out/fix_v12_work/changes12.json'))
F={json.loads(l)['region_id']:json.loads(l) for l in open('out/figures_v3.jsonl')}
random.seed(20261208)
rc=[c[0] for c in ch['recrop']]; pick=random.sample(rc,20); cut=[c[0] for c in ch['cut_by_box']]
print('random recropped',pick); print('cut',cut)
def sheet(ids,name):
    W,H=560,380; sh=Image.new('RGB',(W*3,H*2),'white'); d=ImageDraw.Draw(sh)
    for k,i in enumerate(ids):
        im=Image.open(F[i]['image_png']).convert('RGB'); im.thumbnail((W-10,H-24)); x,y=(k%3)*W,(k//3)*H
        sh.paste(im,(x+4,y+18)); d.text((x+4,y+2),f"{i} p{F[i]['page']} margin {F[i]['image_margin_pt']}",fill='black'); d.rectangle([x+3,y+17,x+4+im.size[0],y+18+im.size[1]],outline='red')
    sh.save(f'out/test_v7/retest/figs/{name}.png')
for k in range(0,20,6): sheet(pick[k:k+6],f'fig_recrop{k//6}')
for k in range(0,12,6): sheet(cut[k:k+6],f'fig_cut{k//6}')
