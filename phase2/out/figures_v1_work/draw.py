import json,textwrap,matplotlib,os
from PIL import Image,ImageDraw,ImageFont
F={o['region_id']:o for o in map(json.loads,open('out/figures_v1.jsonl'))}
font=ImageFont.truetype(os.path.join(matplotlib.get_data_path(),'fonts/ttf/DejaVuSans.ttf'),17)
ids=[3061,3525,3253,874,2467, 5382,6384,3271, 2427,8792]
W=Image.new('RGB',(3000,1500),'gray')
for k,r in enumerate(ids):
    o=F[r]; x,y=(k%5)*600,(k//5)*750
    W.paste(Image.new('RGB',(596,746),'white'),(x,y))
    im=Image.open(o['image_webp']).convert('RGB'); im.thumbnail((590,610)); W.paste(im,(x+3,y+3))
    d=ImageDraw.Draw(W)
    txt=f"p{o['page']} rid {r} [{o['figure_class']}] source={o['caption_source']} no={o['figure_number']}\n"+'\n'.join(textwrap.wrap(o['caption_text'],60)[:4])
    d.multiline_text((x+5,y+625),txt,fill='darkred',font=font)
os.makedirs('out/figures_v1_work/figs',exist_ok=True); W.save('out/figures_v1_work/figs/check10.png')
