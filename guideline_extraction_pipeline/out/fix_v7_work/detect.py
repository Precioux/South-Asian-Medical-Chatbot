"""Underlined > < + = : sign glyph in the text layer with a short drawn horizontal line just under it. Run from phase2/, senv."""
import pymupdf, json, csv, collections
W='out/fix_v7_work'
doc=pymupdf.open('../data/source.pdf')
MAP={'>':'≥','<':'≤','+':'±','=':'≡'}
def signs(pg):
    for b in pg.get_text('rawdict')['blocks']:
        for l in b.get('lines',[]):
            for s in l['spans']:
                for c in s['chars']:
                    ch=c['c']; o=ord(ch)
                    if 0xF000<=o<=0xF0FF and 'ymbol' in s['font']: ch=chr(o-0xF000)
                    if ch in MAP: yield ch,c['c'],pymupdf.Rect(c['bbox']),c['origin'][1],s['size'],s['font'],l['dir']
def hlines(pg):
    """every thin horizontal mark: stroked line, thin rect, or the edge of a path item."""
    out=[]
    for d in pg.get_drawings():
        for it in d['items']:
            if it[0]=='l':
                a,b=it[1],it[2]
                if abs(a.y-b.y)<=0.6 and abs(a.x-b.x)>1: out.append((min(a.x,b.x),min(a.y,b.y),max(a.x,b.x),max(a.y,b.y)+ (d.get('width') or 0),'line'))
            elif it[0] in('re','qu'):
                r=it[1] if it[0]=='re' else it[1].rect
                if r.height<=1.8 and r.width>1: out.append((r.x0,r.y0,r.x1,r.y1,'rect'))
    return out
res=[]; near=[]; n=collections.Counter()
for p in range(1,len(doc)+1):
    pg=doc[p-1]; S=list(signs(pg))
    if not S: continue
    H=hlines(pg)
    for ch,raw,bb,base,size,font,dr in S:
        n[ch]+=1
        w=bb.width
        under=[h for h in H if -1.0<=(h[1]+h[3])/2-base<=0.45*size and min(h[2],bb.x1)-max(h[0],bb.x0)>=0.6*w]
        if not under: continue
        # merge touching pieces on the same y (an underline drawn in segments)
        h=min(under,key=lambda h:h[2]-h[0]); y=(h[1]+h[3])/2
        x0,x1=h[0],h[2]
        for g in sorted(H,key=lambda g:g[0])*2:
            if abs((g[1]+g[3])/2-y)<0.5 and g[0]<=x1+0.6 and g[2]>=x0-0.6: x0,x1=min(x0,g[0]),max(x1,g[2])
        rec=dict(page=p,sign=ch,raw=raw,new=MAP[ch],glyph=[round(v,2) for v in bb],baseline=round(base,2),size=round(size,1),font=font,
                 line=[round(x0,2),round(h[1],2),round(x1,2),round(h[3],2)],line_kind=h[4],ratio=round((x1-x0)/w,2))
        # "about as wide as the glyph"
        (res if (x1-x0)<=1.45*w and x0>=bb.x0-0.35*w and x1<=bb.x1+0.35*w else near).append(rec)
json.dump(dict(cases=res,longer_lines=near,signs_checked=dict(n)),open(f'{W}/detect.json','w'),ensure_ascii=False,indent=1)
print('signs',dict(n))
print('cases',len(res),collections.Counter(r['sign'] for r in res))
for r in res: print(r['page'],r['sign'],r['glyph'],r['line'],r['line_kind'],r['ratio'],r['font'])
print('on a longer/offset line',len(near),collections.Counter(r['sign'] for r in near))
for r in near: print('  ',r['page'],r['sign'],r['glyph'],r['line'],r['ratio'])
