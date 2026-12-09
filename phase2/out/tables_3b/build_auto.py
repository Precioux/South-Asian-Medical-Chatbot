"""Step 3b part 1+2: automatic build of every table and flags -> out/tables_3b/auto.json."""
import sys; sys.path.insert(0,'out/tables_3b')
from lib import *
R=regions(); DL=json.load(open('out/docling_raw.json'))
ADDR=['page','l','t','r','b','region_id','docling_ref','parent_id','caption_of','continues_from']
def base(r,source):
    return dict(region_id=r['region_id'],page=r['page'],box=[r['l'],r['t'],r['r'],r['b']],type=r['type'],source=r['source'],**{k:r.get(k) for k in ADDR if k not in('page','region_id')},grid_source=source)
tables=[]
for r in sorted(R.values(),key=lambda r:(r['page'],r['t'])):
    if r['type']!='table': continue
    t=base(r,'docling'); words=words_in(t['page'],t['box'])
    if not words:
        t.update(grid_source='image_table',image_table=True,cells=[],n_rows=None,n_cols=None,header_rows=0,words=[]); tables.append(t); continue
    tb=DL['tables'][int(r['docling_ref'].split('/')[-1])]['data']; cells=[]; hdr=set()
    for c in tb['table_cells']:
        bb=c.get('bbox'); assert not bb or bb['coord_origin']=='TOPLEFT'
        cells.append(dict(r=c['start_row_offset_idx'],c=c['start_col_offset_idx'],rs=c['end_row_offset_idx']-c['start_row_offset_idx'],cs=c['end_col_offset_idx']-c['start_col_offset_idx'],box=[round(bb[k],2) for k in 'ltrb'] if bb else None))
        if c.get('column_header'): hdr.add(c['start_row_offset_idx'])
    n=0
    while n in hdr: n+=1
    cells=fill_holes(cells); t.update(image_table=False,cells=cells,words=words,header_rows=n); tables.append(t)
# tables inside pictures
# PyMuPDF also finds grids made of flowchart boxes; these pictures were looked at (inpicture_candidates.png) and rejected
REJECT={5513:'snakebite flowchart',6065:'ACS algorithm flowchart',6713:'hypertension flowchart',7132:'HFrEF graphic',8724:'pericarditis flowchart'}
kids=collections.Counter(r.get('parent_id') for r in R.values() if r.get('parent_id') is not None)
nid=max(R)+1
for p in sorted(R.values(),key=lambda r:r['region_id']):
    if p['type']!='picture' or not kids[p['region_id']] or p['region_id'] in REJECT: continue
    pbox=[p['l'],p['t'],p['r'],p['b']]
    if any(t['page']==p['page'] and inside(t['box'],pbox) for t in tables): continue
    cells,bbox=pm_grid(p['page'],pbox)
    if not cells: continue
    nr,nc,_,_=shape(cells)
    if nr<2 or nc<2 or not words_in(p['page'],bbox,0): continue
    t=dict(region_id=nid,page=p['page'],box=bbox,type='table',source='table_in_picture',l=bbox[0],t=bbox[1],r=bbox[2],b=bbox[3],docling_ref=None,parent_id=p['region_id'],caption_of=None,continues_from=None,grid_source='pymupdf_lines',image_table=False)
    nid+=1; cells=fill_holes(cells); t.update(cells=cells,words=words_in(t['page'],bbox,0)); t['header_rows']=None; tables.append(t)
for t in tables:
    if t['image_table']: t.update(failed=[],flagged=False,missing=[],dup=[]); continue
    t['missing'],t['dup']=assign(t['cells'],t['words'])
    t['n_rows'],t['n_cols'],holes,over=shape(t['cells'])
    if t['header_rows'] is None: t['header_rows']=int(header_like(t['page'],t['cells']))
for t in tables:
    if t['image_table']: continue
    failed={}
    if t['missing'] or t['dup']: failed['words_once']=f"missing {len(t['missing'])}, twice {len(t['dup'])}"
    nr,nc,holes,over=shape(t['cells'])
    if holes or over: failed['grid_shape']=f'holes {holes}, overlaps {over}'
    if t['header_rows']==0:
        prev=last_table_of(tables,t['page']-1)
        if not (at_top(t) and prev and same_cols(prev,t)): failed['header']='no header row and not a continuation'
    if t['source']!='table_in_picture':
        pm,_=pm_grid(t['page'],t['box'])
        if pm:
            pm=fill_holes(pm); assign(pm,t['words'])
            sig=lambda cs:{(c['r'],c['c'],c['rs'],c['cs'],c['text']) for c in cs if c['text']}
            if shape(pm)[:2]!=(nr,nc) or sig(pm)!=sig(t['cells']): failed['pymupdf_differs']='pymupdf %dx%d vs docling %dx%d'%(*shape(pm)[:2],nr,nc)
    if t['source']=='table_in_picture': failed['in_picture']='no second grid to compare with: reviewed by eye'
    t['failed']=list(failed); t['failed_detail']=failed; t['flagged']=bool(failed)
json.dump(tables,open('out/tables_3b/auto.json','w'),ensure_ascii=False)
txt=[t for t in tables if not t['image_table']]
print('tables',len(tables),'image',[(t['page'],t['region_id']) for t in tables if t['image_table']])
print('in picture',[(t['page'],t['region_id'],t['parent_id'],t['n_rows'],t['n_cols'],len(t['words'])) for t in tables if t['source']=='table_in_picture'])
print('flagged',sum(t['flagged'] for t in txt),'of',len(txt),collections.Counter(k for t in txt for k in t['failed']))
print('unflagged',sum(not t['flagged'] for t in txt))
