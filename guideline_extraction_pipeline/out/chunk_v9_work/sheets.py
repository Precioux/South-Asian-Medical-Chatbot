import sys
from PIL import Image,ImageDraw
S=sys.argv[1]; name=sys.argv[2]; P=[int(x) for x in sys.argv[3:]]
for k in range(0,len(P),4):
    w,h=850,1202; o=Image.new('RGB',(w*4,h),'white')
    for i,p in enumerate(P[k:k+4]):
        im=Image.open(f'../pages/page_{p:04d}.png').convert('RGB'); o.paste(im.resize((w,int(im.height*w/im.width))),(i*w,0))
        d=ImageDraw.Draw(o); d.rectangle([i*w,0,i*w+w-1,h-1],outline='red'); d.text((i*w+8,8),f'PDF {p}',fill='red')
    o.save(f'{S}/{name}{k//4}.png')
