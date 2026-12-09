"""Printed ink that no chunk points to.  usage (senv, from phase2/): ink.py [chunks.jsonl] [outfile.json]
For every page: pixels darker than 200 (or coloured) of ../pages/page_NNNN.png outside (a) every box of every chunk's regions [+ grid_box of tables, +4 pt], and separately outside the excluded regions of the map.
Connected areas left over (after a 12 px dilation) of at least 60 x 20 px or 2500 ink pixels are listed.  Pictures with chunks but nothing to see (no image_path) are listed too."""
import json,sys,numpy as np,pymupdf
from PIL import Image
from scipy import ndimage
L=lambda p:[json.loads(l) for l in open(p,encoding='utf-8')]
CF=sys.argv[1] if len(sys.argv)>1 else 'out/chunks_v6_256.jsonl'
M={r['region_id']:r for r in L('out/map_filled_v8.jsonl')}; C=L(CF); d=pymupdf.open('../data/source.pdf')
inchunk={}; 
for c in C:
    for e in c['regions']:
        inchunk.setdefault(e['page'],[]).append(e['box'])
        g=M[e['region_id']].get('grid_box')
        if g: inchunk[e['page']].append(g)
excl={}
for r in M.values():
    if r['excluded']: excl.setdefault(r['page'],[]).append([r['l'],r['t'],r['r'],r['b']])
out=[]; skipped=[]
for p in range(1,len(d)+1):
    im=np.asarray(Image.open(f'../pages/page_{p:04d}.png').convert('RGB')).astype(int); H,W,_=im.shape
    ink=(im.sum(2)<600)|((im.max(2)-im.min(2)>60)&(im.min(2)<200))
    pw,ph=d[p-1].rect.width,d[p-1].rect.height; sx,sy=W/pw,H/ph
    def mask(boxes,pad=4):
        for l,t,r,b in boxes: ink[max(0,int((t-pad)*sy)):int((b+pad)*sy)+1, max(0,int((l-pad)*sx)):int((r+pad)*sx)+1]=False
    if d[p-1].rotation: skipped.append(p); continue      # p4-8: boxes are stored unrotated (documented), front pages, excluded
    total=int(ink.sum()); mask(inchunk.get(p,[])); mask(excl.get(p,[]))
    if not ink.any(): continue
    lab,n=ndimage.label(ndimage.binary_dilation(ink,iterations=12))
    for k,sl in enumerate(ndimage.find_objects(lab),1):
        px=int((ink[sl]&(lab[sl]==k)).sum()); ys,xs=sl
        w,h=xs.stop-xs.start-24,ys.stop-ys.start-24
        if (w>=60 and h>=20 and px>=400) or px>=2500:
            out.append(dict(page=p,box=[round(xs.start/sx+4,1),round(ys.start/sy+4,1),round(xs.stop/sx-4,1),round(ys.stop/sy-4,1)],ink_px=px,
                            page_has_chunk=p in inchunk))
noimg=[(c['chunk_id'],c['figure_id'],c['pdf_pages']) for c in C if c['type']=='figure' and not c['image_path']]
json.dump(dict(areas=out,figure_chunks_without_image=noimg,pages_not_checked=skipped),open(sys.argv[2] if len(sys.argv)>2 else 'out/chunk_v7_work/ink_v6.json','w'),indent=1)
print('areas',len(out),'on pages',len({a['page'] for a in out}),'| on pages with chunks',sum(a['page_has_chunk'] for a in out),'| not checked',skipped,'| figure chunks without image',noimg)
for a in sorted(out,key=lambda a:-a['ink_px']): print(a['page'],a['box'],a['ink_px'],'' if a['page_has_chunk'] else '(page has no chunk)')
