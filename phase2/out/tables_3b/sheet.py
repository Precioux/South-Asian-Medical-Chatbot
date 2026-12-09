import sys; sys.path.insert(0,'out/tables_3b')
from lib import *
T={t['region_id']:t for t in json.load(open('out/tables_3b/auto.json'))}
ims=[]
for rid in range(9377,9384):
    t=T[rid]; p=regions()[t['parent_id']]
    draw(dict(t,box=[p['l'],p['t']+16,p['r'],p['b']]),'out/tables_3b/_t.png',dpi=70)
    im=Image.open('out/tables_3b/_t.png').copy(); ImageDraw.Draw(im).text((5,5),f"{rid} p{t['page']}",fill=(0,150,0)); ims.append(im)
W=max(sum(i.width for i in ims[:4]),sum(i.width for i in ims[4:])); h1=max(i.height for i in ims[:4]); M=Image.new('RGB',(W,h1+max(i.height for i in ims[4:])),'white')
for row,y in ((ims[:4],0),(ims[4:],h1)):
    x=0
    for i in row: M.paste(i,(x,y)); ImageDraw.Draw(M).line([(x,y),(x,y+i.height)],fill=(0,150,0),width=3); x+=i.width
M.save('out/tables_3b/inpicture_candidates.png')
