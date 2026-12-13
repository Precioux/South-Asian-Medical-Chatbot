"""Crop every picture region from the PDF page: box + 6 pt, 200 dpi."""
import json,pymupdf
D=pymupdf.open('../data/source.pdf'); V='out/figures_v1_work'; man=[]
for m in json.load(open('out/tables_v2_work/picture_classes.json')):
    pg=D[m['page']-1]; l,t,r,b=m['box']
    clip=pymupdf.Rect(l-6,t-6,r+6,b+6)&pg.rect
    pg.get_pixmap(dpi=200,clip=clip).save(f"{V}/crops/{m['region_id']}.png")
    man.append(dict(region_id=m['region_id'],page=m['page'],box=m['box'],crop=[round(v,2) for v in clip],class_3c=m['class']))
json.dump(man,open(V+'/manifest.json','w'))
print(len(man))
