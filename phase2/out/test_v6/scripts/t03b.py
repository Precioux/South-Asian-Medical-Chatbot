import fitz,json
doc=fitz.open('../data/source.pdf'); hits=[]
for pn in range(len(doc)):
    pg=doc[pn]
    if pn+1 in range(4,9): continue
    segs=[]
    for d in pg.get_drawings():
        r=d['rect']
        if r.height<=1.5 and 1<r.width<14: segs.append(r)
    if not segs: continue
    for b in pg.get_text('rawdict')['blocks']:
        for l in b.get('lines',[]):
            for s in l['spans']:
                for ch in s['chars']:
                    if ch['c'] in '><=+':
                        x0,y0,x1,y1=ch['bbox']; w=x1-x0
                        for r in segs:
                            if abs((r.x0+r.x1)/2-(x0+x1)/2)<w*0.5 and r.width<=1.6*w and y0+(y1-y0)*0.55<=r.y0<=y1+1.5 and r.width>=0.5*w:
                                hits.append((pn+1,ch['c'],[round(v,1) for v in ch['bbox']],[round(v,1) for v in (r.x0,r.y0,r.x1,r.y1)]))
print(len(hits))
for h in hits: print(h)
