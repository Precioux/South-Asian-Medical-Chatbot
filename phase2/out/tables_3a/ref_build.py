"""Build reference cells from a hand-written spec. usage: ref_build.py spec.json  -> prints grid, writes overlay png.
Spec (text-layer tables):
 {"rid":N,"rows":[y0..yn],"cols":[x0..xm]  (boundaries in PDF pt, page coords),
  "merges":[[r0,c0,r1,c1],..] (inclusive grid indices), "header_rows":k,
  "override":{"r,c":"text"}  (cell text typed by eye; use when the word assignment is wrong),
  "notes":"..."}
Spec (image tables, no text layer): {"rid":N,"cells":[{"r":..,"c":..,"rs":1,"cs":1,"text":".."}],"nrows":..,"ncols":..,"header_rows":k,"notes":".."}"""
import sys,json
from common import *
from PIL import Image,ImageDraw
def build(spec):
    rid=spec['rid']
    if 'cells' in spec:
        cells=[dict(r=c['r'],c=c['c'],rs=c.get('rs',1),cs=c.get('cs',1),text=c['text']) for c in spec['cells']]
        return dict(rid=rid,page=regions()[rid]['page'],nrows=spec['nrows'],ncols=spec['ncols'],header_rows=spec.get('header_rows',0),cells=cells,image_table=True,notes=spec.get('notes',''),mode='typed')
    R,C=spec['rows'],spec['cols']; nr,nc=len(R)-1,len(C)-1
    owner={}; cells=[]
    for m in spec.get('merges',[]):
        r0,c0,r1,c1=m
        for r in range(r0,r1+1):
            for c in range(c0,c1+1): owner[(r,c)]=(r0,c0)
    for r in range(nr):
        for c in range(nc):
            if (r,c) in owner and owner[(r,c)]!=(r,c): continue
            r1,c1=r,c
            for m in spec.get('merges',[]):
                if m[0]==r and m[1]==c: r1,c1=m[2],m[3]
            cells.append(dict(r=r,c=c,rs=r1-r+1,cs=c1-c+1,box=[C[c],R[r],C[c1+1],R[r1+1]]))
    words=table_words(rid); used={}
    for w in words:
        cx,cy=(w['bbox'][0]+w['bbox'][2])/2,(w['bbox'][1]+w['bbox'][3])/2
        for k,cl in enumerate(cells):
            b=cl['box']
            if b[0]<=cx<b[2] and b[1]<=cy<b[3]: used.setdefault(k,[]).append(w); break
        else: used.setdefault('none',[]).append(w)
    for k,cl in enumerate(cells):
        ws=sorted(used.get(k,[]),key=lambda w:(round(w['bbox'][1]/3),w['bbox'][0]))
        cl['text']=norm(' '.join(w['text'] for w in ws)); cl['word_ids']=[w['id'] for w in ws]
        o=spec.get('override',{}).get(f"{cl['r']},{cl['c']}")
        if o is not None: cl['text']=o; cl['overridden']=True
    return dict(rid=rid,page=regions()[rid]['page'],nrows=nr,ncols=nc,header_rows=spec.get('header_rows',0),cells=cells,words_total=len(words),
                words_unassigned=[w['text'] for w in used.get('none',[])],image_table=False,notes=spec.get('notes',''),mode='geometry',rows=R,cols=C)
def overlay(ref,path,dpi=200):
    r=regions()[ref['rid']]; pad=6
    clip=fitz.Rect(max(0,r['l']-pad),max(0,r['t']-pad),min(612,r['r']+pad),min(792,r['b']+pad))
    pm=PDF[r['page']-1].get_pixmap(dpi=dpi,clip=clip); pm.save('/tmp/_x.png') if False else None
    im=Image.frombytes('RGB',(pm.width,pm.height),pm.samples); d=ImageDraw.Draw(im); s=dpi/72
    for cl in ref['cells']:
        if 'box' in cl:
            b=cl['box']; d.rectangle([(b[0]-clip.x0)*s,(b[1]-clip.y0)*s,(b[2]-clip.x0)*s,(b[3]-clip.y0)*s],outline=(255,0,0),width=2)
            d.text(((b[0]-clip.x0)*s+3,(b[1]-clip.y0)*s+2),f"{cl['r']},{cl['c']}",fill=(0,0,255))
    im.save(path)
def span(cl): return '' if cl['rs']==cl['cs']==1 else ' span %dx%d'%(cl['rs'],cl['cs'])
if __name__=='__main__':
    spec=json.load(open(sys.argv[1])); ref=build(spec)
    base=sys.argv[1].rsplit('.',1)[0]
    json.dump(ref,open(base+'.built.json','w'),indent=1,ensure_ascii=False)
    if not ref['image_table']: overlay(ref,base+'.overlay.png')
    print(f"rid {ref['rid']} p{ref['page']} {ref['nrows']}x{ref['ncols']} header_rows={ref['header_rows']} cells={len(ref['cells'])}")
    if ref.get('words_unassigned'): print('UNASSIGNED WORDS:',ref['words_unassigned'])
    for cl in ref['cells']: print(f"[{cl['r']},{cl['c']}]{span(cl)}: {cl['text']}")
