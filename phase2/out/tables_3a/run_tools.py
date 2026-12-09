"""Run every table tool on the reference set. Output: out/tables_3a/tool_out/<tool>/<rid>.json
 {cells:[{r,c,rs,cs,box,text_own,text_words}], runtime_s, error}
usage: run_tools.py [tool ...]"""
import time,traceback,logging,warnings
warnings.filterwarnings('ignore'); logging.disable(logging.CRITICAL)
from common import *
import pdfplumber,camelot
VERS={}
def versions():
    import importlib.metadata as m
    return {n:m.version(n) for n in ('PyMuPDF','pdfplumber','camelot-py','pdfminer.six','pypdfium2','docling-core')}
TOL=2.5
def cluster(vals):
    vals=sorted(vals); out=[]
    for v in vals:
        if out and v-out[-1][-1]<=TOL: out[-1].append(v)
        else: out.append([v])
    return [sum(g)/len(g) for g in out]
def idx(bounds,v): return min(range(len(bounds)),key=lambda i:abs(bounds[i]-v))
def grid(boxes_text):
    """[(x0,y0,x1,y1,text)] -> cells with r,c,rs,cs (boundaries clustered)."""
    if not boxes_text: return []
    xs=cluster([b[0] for b in boxes_text]+[b[2] for b in boxes_text]); ys=cluster([b[1] for b in boxes_text]+[b[3] for b in boxes_text])
    out=[]
    for x0,y0,x1,y1,t in boxes_text:
        c,c1,r,r1=idx(xs,x0),idx(xs,x1),idx(ys,y0),idx(ys,y1)
        if c1<=c or r1<=r: continue
        out.append(dict(r=r,c=r*0+c,rs=r1-r,cs=c1-c,box=[x0,y0,x1,y1],text_own=norm(t)))
    return out
def biggest(tables,area):
    return max(tables,key=area) if tables else None
def t_pymupdf(rid,strategy):
    r=regions()[rid]; tf=PDF[r['page']-1].find_tables(clip=fitz.Rect(*table_box(rid)),strategy=strategy)
    t=biggest(tf.tables,lambda t:(t.bbox[2]-t.bbox[0])*(t.bbox[3]-t.bbox[1]))
    if not t: return []
    data=t.extract(); cells=[]
    # map cell rect -> text via row/col grid of t.cells
    rows=t.rows
    for ri,row in enumerate(rows):
        for ci,cb in enumerate(row.cells):
            if cb is None: continue
            txt=data[ri][ci] if ri<len(data) and ci<len(data[ri]) else ''
            cells.append((cb[0],cb[1],cb[2],cb[3],txt or ''))
    return grid(cells)
_plum={}
def plumber_page(p):
    if 'pdf' not in _plum: _plum['pdf']=pdfplumber.open('../data/source.pdf')
    return _plum['pdf'].pages[p-1]
def t_plumber(rid,strategy):
    r=regions()[rid]; pg=plumber_page(r['page']).crop(tuple(max(0,v) for v in table_box(rid)),strict=False)
    st=dict(vertical_strategy=strategy,horizontal_strategy=strategy)
    ts=pg.find_tables(st)
    t=biggest(ts,lambda t:(t.bbox[2]-t.bbox[0])*(t.bbox[3]-t.bbox[1]))
    if not t: return []
    ex=t.extract()
    cells=[]
    rows=t.rows
    for ri,row in enumerate(rows):
        for ci,cb in enumerate(row.cells):
            if cb is None: continue
            txt=ex[ri][ci] if ri<len(ex) and ci<len(ex[ri]) else ''
            cells.append((cb[0],cb[1],cb[2],cb[3],txt or ''))
    return grid(cells)
def t_camelot(rid,flavor):
    r=regions()[rid]; x0,t,x1,b=table_box(rid)
    ts=camelot.read_pdf('../data/source.pdf',pages=str(r['page']),flavor=flavor,table_areas=[f"{x0},{792-t},{x1},{792-b}"])
    if not len(ts): return []
    T=biggest(list(ts),lambda T:T.shape[0]*T.shape[1]); cl=T.cells; nr,nc=len(cl),len(cl[0])
    # merge cells across absent borders (lattice spans); stream cells have all borders False -> use per-cell boxes
    parent={}
    def find(a):
        while parent.setdefault(a,a)!=a: parent[a]=parent[parent[a]]; a=parent[a]
        return a
    big=lambda c:(c.x2-c.x1)>=4 and (c.y2-c.y1)>=4   # Camelot 2.x pads the table with 1-3 pt edge strips: ignore them
    for i in range(nr):
        for j in range(nc):
            if not big(cl[i][j]): continue
            find((i,j))
            if flavor=='lattice':
                if j+1<nc and big(cl[i][j+1]) and not cl[i][j].right and not cl[i][j+1].left: parent[find((i,j+1))]=find((i,j))
                if i+1<nr and big(cl[i+1][j]) and not cl[i][j].bottom and not cl[i+1][j].top: parent[find((i+1,j))]=find((i,j))
    groups={}
    for i in range(nr):
        for j in range(nc):
            if big(cl[i][j]): groups.setdefault(find((i,j)),[]).append((i,j))
    cells=[]
    for g in groups.values():
        cs=[cl[i][j] for i,j in g]
        x0_=min(c.x1 for c in cs); x1_=max(c.x2 for c in cs); y0_=792-max(c.y2 for c in cs); y1_=792-min(c.y1 for c in cs)
        txt=' '.join(T.data[i][j] for i,j in sorted(g) if T.data[i][j])
        cells.append((x0_,y0_,x1_,y1_,txt))
    return grid(cells)
_dl=None
def t_docling(rid):
    global _dl
    if _dl is None: _dl=json.load(open('out/docling_raw.json'))
    reg=regions()[rid]; ref=reg.get('docling_ref')
    if not ref or '/tables/' not in ref: return []
    tb=_dl['tables'][int(ref.split('/')[-1])]; H=792; cells=[]
    for c in tb['data']['table_cells']:
        bb=c.get('bbox')
        if not bb: continue
        top=H-bb['t'] if bb.get('coord_origin','BOTTOMLEFT')=='BOTTOMLEFT' else bb['t']; bot=H-bb['b'] if bb.get('coord_origin','BOTTOMLEFT')=='BOTTOMLEFT' else bb['b']
        cells.append(dict(r=c['start_row_offset_idx'],c=c['start_col_offset_idx'],rs=c['end_row_offset_idx']-c['start_row_offset_idx'],cs=c['end_col_offset_idx']-c['start_col_offset_idx'],box=[bb['l'],min(top,bot),bb['r'],max(top,bot)],text_own=norm(c.get('text',''))))
    return cells   # indices as Docling gives them
TOOLS={'pymupdf_lines':lambda r:t_pymupdf(r,'lines'),'pymupdf_text':lambda r:t_pymupdf(r,'text'),
       'plumber_lines':lambda r:t_plumber(r,'lines'),'plumber_text':lambda r:t_plumber(r,'text'),
       'camelot_lattice':lambda r:t_camelot(r,'lattice'),'camelot_stream':lambda r:t_camelot(r,'stream'),'docling':t_docling}
def words_into_cells(cells,rid):
    """variant (b): text = text-layer words whose centre is in the (smallest) cell box."""
    ws=table_words(rid); area=lambda c:(c['box'][2]-c['box'][0])*(c['box'][3]-c['box'][1])
    order=sorted(range(len(cells)),key=lambda k:area(cells[k])); got={k:[] for k in range(len(cells))}
    for w in ws:
        cx,cy=(w['bbox'][0]+w['bbox'][2])/2,(w['bbox'][1]+w['bbox'][3])/2
        for k in order:
            b=cells[k]['box']
            if b[0]<=cx<b[2] and b[1]<=cy<b[3]: got[k].append(w); break
    for k,c in enumerate(cells):
        c['text_words']=norm(' '.join(w['text'] for w in sorted(got[k],key=lambda w:(round(w['bbox'][1]/3),w['bbox'][0]))))
    return cells
if __name__=='__main__':
    names=sys.argv[1:] or list(TOOLS)
    rset=json.load(open('out/tables_3a/reference_set.json'))['tables']
    json.dump(versions(),open('out/tables_3a/versions.json','w'),indent=1)
    for tn in names:
        os.makedirs(f'out/tables_3a/tool_out/{tn}',exist_ok=True)
        for t in rset:
            rid=t['region_id']; t0=time.time(); err=None; cells=[]
            try: cells=TOOLS[tn](rid)
            except Exception as e: err=traceback.format_exc(limit=2)
            rt=time.time()-t0
            if cells: words_into_cells(cells,rid)
            json.dump(dict(rid=rid,tool=tn,runtime_s=rt,error=err,cells=cells),open(f'out/tables_3a/tool_out/{tn}/{rid}.json','w'),ensure_ascii=False)
        print(tn,'done',flush=True)
