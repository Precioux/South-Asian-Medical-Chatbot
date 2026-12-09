"""Shared helpers for step 3b (run from phase2/ with senv python)."""
import sys,json,re,collections
sys.path.insert(0,'out/tables_3a')
from common import PDF,regions,page_words,norm
import fitz
from PIL import Image,ImageDraw
D='out/tables_3b'
def centre(b): return ((b[0]+b[2])/2,(b[1]+b[3])/2)
def inside(b,box): cx,cy=centre(b); return box[0]<=cx<box[2] and box[1]<=cy<box[3]
def words_in(page,box,pad=2):
    """text-layer words (decoded, ^/_) whose centre is in box+pad; ids are stable."""
    b=(box[0]-pad,box[1]-pad,box[2]+pad,box[3]+pad)
    ws=sorted([w for w in page_words(page) if inside(w,b)],key=lambda w:(round(w[1]/2),w[0]))
    return [dict(id=i,bbox=[round(v,2) for v in w[:4]],text=w[4]) for i,w in enumerate(ws)]
def join(ws):
    """reading order: group words into lines by vertical overlap, then left to right."""
    lines=[]
    for w in sorted(ws,key=lambda w:(w['bbox'][1]+w['bbox'][3])/2):
        cy=(w['bbox'][1]+w['bbox'][3])/2
        if lines and cy<lines[-1][0]+0.5*(w['bbox'][3]-w['bbox'][1]): lines[-1][1].append(w)
        else: lines.append([cy,[w]])
    return norm(' '.join(w['text'] for _,l in lines for w in sorted(l,key=lambda w:w['bbox'][0])))
def assign(cells,words):
    """each word -> every cell whose box holds its centre is counted; text goes to the smallest one."""
    got=collections.defaultdict(list); miss=[]; dup=[]
    for w in words:
        hit=[k for k,c in enumerate(cells) if c['box'] and inside(w['bbox'],c['box'])]
        if not hit: miss.append(w['id']); continue
        if len(hit)>1: dup.append(w['id'])
        got[min(hit,key=lambda k:(cells[k]['box'][2]-cells[k]['box'][0])*(cells[k]['box'][3]-cells[k]['box'][1]))].append(w)
    for k,c in enumerate(cells):
        c['word_ids']=[w['id'] for w in got[k]]; c['text']=join(got[k])
    return miss,dup
def shape(cells):
    nr=max([c['r']+c['rs'] for c in cells],default=0); nc=max([c['c']+c['cs'] for c in cells],default=0)
    occ=collections.Counter((i,j) for c in cells for i in range(c['r'],c['r']+c['rs']) for j in range(c['c'],c['c']+c['cs']))
    return nr,nc,nr*nc-len(occ),sum(v>1 for v in occ.values())
def fill_holes(cells):
    """add empty cells for grid positions no cell covers; box from the row/column extents of single-span cells."""
    nr,nc,_,_=shape(cells)
    occ={(i,j) for c in cells for i in range(c['r'],c['r']+c['rs']) for j in range(c['c'],c['c']+c['cs'])}
    for i in range(nr):
        for j in range(nc):
            if (i,j) in occ: continue
            rr=[c['box'] for c in cells if c['r']==i and c['rs']==1 and c['box']]; cc=[c['box'] for c in cells if c['c']==j and c['cs']==1 and c['box']]
            box=[min(b[0] for b in cc),min(b[1] for b in rr),max(b[2] for b in cc),max(b[3] for b in rr)] if rr and cc else None
            cells.append(dict(r=i,c=j,rs=1,cs=1,box=box,filled=True))
    cells.sort(key=lambda c:(c['r'],c['c'])); return cells
def pm_grid(page,box):
    """PyMuPDF lines grid clipped to box -> (cells, bbox) of the biggest table, or ([],None)."""
    tf=PDF[page-1].find_tables(clip=fitz.Rect(box[0]-2,box[1]-2,box[2]+2,box[3]+2),strategy='lines')
    if not tf.tables: return [],None
    t=max(tf.tables,key=lambda t:(t.bbox[2]-t.bbox[0])*(t.bbox[3]-t.bbox[1]))
    bx=[cb for row in t.rows for cb in row.cells if cb]
    def clus(v):
        out=[]
        for x in sorted(v):
            if out and x-out[-1][-1]<=2.5: out[-1].append(x)
            else: out.append([x])
        return [sum(g)/len(g) for g in out]
    xs=clus([b[0] for b in bx]+[b[2] for b in bx]); ys=clus([b[1] for b in bx]+[b[3] for b in bx])
    ix=lambda L,v:min(range(len(L)),key=lambda i:abs(L[i]-v))
    cells=[]
    for b in bx:
        c,c1,r,r1=ix(xs,b[0]),ix(xs,b[2]),ix(ys,b[1]),ix(ys,b[3])
        if c1>c and r1>r: cells.append(dict(r=r,c=c,rs=r1-r,cs=c1-c,box=[round(v,2) for v in b]))
    return cells,[round(v,2) for v in t.bbox]
_spans={}
def header_like(page,cells):
    """row 0 bold or shaded (used only for grids without Docling header flags)."""
    pg=PDF[page-1]
    if page not in _spans:
        _spans[page]=([(s['bbox'],bool(s['flags']&16) or 'Bold' in s['font']) for b in pg.get_text('dict')['blocks'] for l in b.get('lines',[]) for s in l['spans'] if s['text'].strip()],
                      [(d['rect'],d['fill']) for d in pg.get_drawings() if d.get('fill') and d['rect'].width>8 and d['rect'].height>5 and sum(d['fill'])<2.95])
    spans,fills=_spans[page]
    r0=[c for c in cells if c['r']==0 and c['text'] and c['box']]
    if not r0: return False
    s=[bold for c in r0 for bb,bold in spans if inside(bb,c['box'])]
    f=lambda c:next((tuple(col) for rc,col in reversed(fills) if rc.x0<=centre(c['box'])[0]<=rc.x1 and rc.y0<=centre(c['box'])[1]<=rc.y1),None)
    a={f(c) for c in r0}; b={f(c) for c in cells if c['r']>0 and c['box']}
    return (bool(s) and sum(s)/len(s)>=0.8) or (a!={None} and not (a&b))
def at_top(t):
    """no body region of the page lies above the table (headers/captions/footers ignored)."""
    return not any(x['page']==t['page'] and x['type'] not in ('page_header','page_footer','caption','section_header','picture','page_background','table') and x['b']<=t['box'][1]+2 and x.get('parent_id') is None for x in regions().values()) \
           and not any(x['page']==t['page'] and x['type']=='table' and x['b']<=t['box'][1]+2 and x['region_id']!=t['region_id'] for x in regions().values())
def col_x(t):
    """column x positions: vertical ruling lines inside the box, else left edges of the grid columns."""
    page,box=t['page'],t['box']; B=fitz.Rect(box[0]-4,box[1]-4,box[2]+4,box[3]+4); xs=[]
    for d in PDF[page-1].get_drawings():
        for it in d['items']:
            if it[0]=='l' and abs(it[1].x-it[2].x)<1 and abs(it[1].y-it[2].y)>8 and B.contains(it[1]) and B.contains(it[2]): xs.append(it[1].x)
            elif it[0]=='re' and it[1].width<2 and it[1].height>8 and B.intersects(it[1]): xs.append(it[1].x0)
    if len(xs)<2:
        xs=[min(c['box'][0] for c in t['cells'] if c['c']==j and c['box']) for j in range(t['n_cols']) if any(c['c']==j and c['box'] for c in t['cells'])]
        return 'cells',sorted(xs)
    out=[]
    for x in sorted(xs):
        if not out or x-out[-1]>5: out.append(x)
    return 'lines',out
def same_cols(a,b):
    (ka,xa),(kb,xb)=col_x(a),col_x(b)
    return ka==kb and len(xa)==len(xb) and all(abs(p-q)<=5 for p,q in zip(xa,xb))
def last_table_of(tables,page):
    L=[t for t in tables if t['page']==page and not t.get('image_table')]
    return max(L,key=lambda t:t['box'][3]) if L else None
def draw(t,path,dpi=150,full=False,color=(220,0,0)):
    pg=PDF[t['page']-1]; b=t['box']
    clip=pg.rect if full else fitz.Rect(max(0,b[0]-8),max(0,b[1]-24),min(pg.rect.width,b[2]+8),min(pg.rect.height,b[3]+8))
    pm=pg.get_pixmap(dpi=dpi,clip=clip); im=Image.frombytes('RGB',(pm.width,pm.height),pm.samples); d=ImageDraw.Draw(im); s=dpi/72
    for c in t['cells']:
        if not c['box']: continue
        x0,y0,x1,y1=c['box']; d.rectangle([(x0-clip.x0)*s,(y0-clip.y0)*s,(x1-clip.x0)*s,(y1-clip.y0)*s],outline=color,width=2)
        d.text(((x0-clip.x0)*s+2,(y0-clip.y0)*s+1),f"{c['r']},{c['c']}",fill=(0,0,255))
    im.save(path)
def grid_text(t):
    return '\n'.join(f"[{c['r']},{c['c']}]"+('' if c['rs']==c['cs']==1 else ' span %dx%d'%(c['rs'],c['cs']))+f" {c['text']}" for c in t['cells'])
