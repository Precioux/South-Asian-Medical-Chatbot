import sys
from PIL import Image,ImageDraw
# usage: sheets.py name p1 p2 ...
name=sys.argv[1]; ps=[int(x) for x in sys.argv[2:]]
W=850; ims=[]
for p in ps:
    im=Image.open(f'../pages/page_{p:04d}.png').convert('RGB'); im=im.resize((W,round(im.height*W/im.width))); d=ImageDraw.Draw(im); d.text((5,5),f'PDF {p}',fill='red'); ims.append(im)
S=Image.new('RGB',(W*len(ims)+10*(len(ims)-1),max(i.height for i in ims)),'black')
x=0
for im in ims: S.paste(im,(x,0)); x+=W+10
S.save(f'out/test_v10/figs/{name}.png')
