"""Printed >= / <= made as an underlined > or <: the text layer holds only > or <. Detected on the pdfium render."""
from lib import *
import numpy as np
S=5
res=[];n=0
for p in range(1,475):
    cs=[c for c in chars(p) if c[0] in '<>']
    if not cs: continue
    im=np.array(DOC[p-1].render(scale=S).to_pil().convert('L'))
    for c in cs:
        n+=1
        lx0,ly0,lx1,ly1=c[6]   # loose box
        x0,x1,y1=c[1],c[3],c[4]
        found=None
        for yy in range(int((y1+0.3)*S),min(im.shape[0],int((y1+5)*S))):
            row=im[yy]
            a,b=int(x0*S),int(x1*S)+1
            if (row[a:b]<140).mean()>0.95:
                # extent of the dark run through the glyph
                l=a
                while l>0 and row[l-1]<140: l-=1
                r=b
                while r<len(row)-1 and row[r]<140: r+=1
                if (r-l)/S < (x1-x0)+7: found=(yy/S,(r-l)/S); break
        if found:
            holder=[]
            cx,cy=(c[1]+c[3])/2,(c[2]+c[4])/2
            for rr in PAGE[p]:
                for w in (rr.get('words') or [])+[w for k in rr.get('cells') or [] for w in k['words']]:
                    if w[1]-.5<=cx<=w[3]+.5 and w[2]-1<=cy<=w[4]+1: holder.append((rr['region_id'],w[5]))
            res.append((p,c[0],round(c[1],1),round(c[2],1),holder[0][0] if holder else None,holder[0][1] if holder else None,ID[holder[0][0]]['type'] if holder else None))
write_csv('t03_underlined_comparators.csv',['page','char_in_text_layer','x','y','region_id','map_word','type'],res)
print('comparators checked',n,'underlined',len(res))
for x in res: print(x)
from PIL import Image
crops=[]
for p,ch,x,y,*_ in res[:40]:
    im=DOC[p-1].render(scale=3).to_pil()
    crops.append((p,im.crop((int((x-40)*3),int((y-6)*3),int((x+50)*3),int((y+18)*3)))))
if crops:
    sh=Image.new('RGB',(280*4,92*((len(crops)+3)//4)),'white')
    from PIL import ImageDraw
    d=ImageDraw.Draw(sh)
    for k,(p,c) in enumerate(crops):
        X,Y=(k%4)*280,(k//4)*92; sh.paste(c,(X,Y+14)); d.text((X+2,Y),f'p{p}',fill='red'); d.rectangle([X,Y,X+279,Y+91],outline='gray')
    sh.save(f'{T}/figs/underlined_comparators.png')
