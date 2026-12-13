"""usage: zoom.py <rid> x0 y0 x1 y1   (fractions 0-1 of the table crop) -> prints the path of a high-zoom render."""
import sys,json
sys.path.insert(0,'out/tables_3a')
from common import PDF
import pymupdf
rid=int(sys.argv[1]); f=[float(v) for v in sys.argv[2:6]]
m=next(m for m in json.load(open('out/tables_v1_work/img_crops/manifest.json')) if m['region_id']==rid)
x0,y0,x1,y1=[v*72/200 for v in m['crop_px']]
r=pymupdf.Rect(x0+f[0]*(x1-x0),y0+f[1]*(y1-y0),x0+f[2]*(x1-x0),y0+f[3]*(y1-y0))
p=f'out/tables_v1_work/img/zoom_{rid}.png'; PDF[m['page']-1].get_pixmap(dpi=min(900,int(1500*72/max(r.width,r.height))),clip=r).save(p); print(p)
