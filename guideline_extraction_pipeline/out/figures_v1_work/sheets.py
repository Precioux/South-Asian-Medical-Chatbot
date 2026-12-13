"""3x3 sheets (650 px tiles) of the picture crops for the class re-check; 'other' of pages 1-8/16 included."""
import json
from PIL import Image,ImageDraw
V='out/figures_v1_work'; M=json.load(open(V+'/manifest.json'))
for k in range(0,len(M),9):
    S=Image.new('RGB',(1980,1980),'gray')
    for i,m in enumerate(M[k:k+9]):
        im=Image.open(f"{V}/crops/{m['region_id']}.png").convert('RGB'); s=min(650/im.width,632/im.height)
        im=im.resize((max(1,int(im.width*s)),max(1,int(im.height*s))),Image.LANCZOS)
        t=Image.new('RGB',(656,656),'white'); t.paste(im,(3,20)); d=ImageDraw.Draw(t); d.text((5,5),f"#{k+i} p{m['page']} {m['region_id']} [{m['class_3c']}]",fill=(0,0,255)); d.rectangle([0,0,655,655],outline=(255,0,0),width=2)
        S.paste(t,(660*(i%3),660*(i//3)))
    S.save(f'{V}/sheets/s{k//9:02d}.png')
print((len(M)+8)//9)
