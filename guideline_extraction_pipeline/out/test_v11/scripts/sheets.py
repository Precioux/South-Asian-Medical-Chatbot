import sys,pymupdf
from PIL import Image,ImageDraw,ImageFont
doc=pymupdf.open('../data/source.pdf')
name=sys.argv[1]; ps=[int(x) for x in sys.argv[2:]]
ims=[]
for p in ps:
    s=800/doc[p-1].rect.width
    pix=doc[p-1].get_pixmap(matrix=pymupdf.Matrix(s,s)); im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
    ImageDraw.Draw(im).text((5,2),f'PDF {p}',fill='red',font=ImageFont.load_default(size=18)); ims.append(im)
S=Image.new('RGB',(810*len(ims),max(i.height for i in ims)),'black')
for k,im in enumerate(ims): S.paste(im,(810*k,0))
S.save(f'out/test_v11/figs/{name}.png')
