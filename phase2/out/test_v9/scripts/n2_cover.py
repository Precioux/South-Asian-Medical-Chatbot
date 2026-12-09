"""Own N2 method. (a) every PDF text-layer word (pdfium-independent: PyMuPDF words) not in an excluded region must appear in the text/search_text of a chunk citing that page or a neighbour.
(b) every placed raster image: which chunk shows it. (c) ink (150 dpi, dark or coloured pixels) outside the boxes of chunk regions and excluded regions."""
import json,collections,re,unicodedata,pymupdf,numpy as np
from scipy import ndimage
M=list(map(json.loads,open('out/map_filled_v8.jsonl')));R={r['region_id']:r for r in M}
C=list(map(json.loads,open('out/chunks_v7_256.jsonl')))
doc=pymupdf.open('../data/source.pdf')
def nz(s):
    s=unicodedata.normalize('NFKC',s or '').lower()
    return re.sub(r'[^0-9a-z<>≤≥=%+ក-៿]','',s)
txt=collections.defaultdict(str);stx=collections.defaultdict(str);boxes=collections.defaultdict(list)
for c in C:
    pages={g['page'] for g in c['regions']}|set(c['pdf_pages'])
    for p in pages: txt[p]+=' '+nz(c['text']); stx[p]+=' '+nz(c['search_text'])
    for g in c['regions']: boxes[g['page']].append(g['box'])
ex=collections.defaultdict(list)
for r in M:
    if r['excluded']: ex[r['page']].append([r['l'],r['t'],r['r'],r['b']])
inside=lambda x,y,bs,pad=1:any(b[0]-pad<=x<=b[2]+pad and b[1]-pad<=y<=b[3]+pad for b in bs)
miss=collections.defaultdict(list);only_s=collections.defaultdict(list)
for pn in range(1,len(doc)+1):
    if pn<=8: continue
    for w in doc[pn-1].get_text('words'):
        k=nz(w[4])
        if not k: continue
        cx,cy=(w[0]+w[2])/2,(w[1]+w[3])/2
        if inside(cx,cy,ex[pn]) : continue
        if k in txt[pn]: continue
        if k in stx[pn]: only_s[pn].append(w[4]); continue
        miss[pn].append((w[4],round(cx),round(cy)))
print('(a) pages with words in no chunk',len(miss),'words',sum(map(len,miss.values())),'; words only in search_text',sum(map(len,only_s.values())))
for p,v in sorted(miss.items()): print('  p',p,len(v),' '.join(x[0] for x in v)[:300])
print('(b) raster images not shown by a figure image / image table')
shown=collections.defaultdict(list)
for c in C:
    if c['image_path']:
        i=c['figure_id'] if c['figure_id'] is not None else c['table_id']
        shown[R[i]['page']].append([R[i][k] for k in 'ltrb'])
imgs=[]
for pn in range(9,len(doc)+1):
    pg=doc[pn-1]
    for im in pg.get_image_info():
        b=pymupdf.Rect(im['bbox'])&pg.rect
        if b.width<40 or b.height<20: continue
        A=b.width*b.height
        cov=max([ (b&pymupdf.Rect(s)).get_area()/A for s in shown[pn]]+[0])
        if cov<0.9: imgs.append((pn,[round(v) for v in b],round(cov,2),round(max([(b&pymupdf.Rect(s)).get_area()/A for s in ex[pn]]+[0]),2)))
for x in imgs: print('  p%d img %s cov_by_shown_image %s cov_excluded %s'%x)
print('(b) n',len(imgs))
# (c)
found=[]
for pn in range(9,len(doc)+1):
    S=150/72
    pix=doc[pn-1].get_pixmap(dpi=150)
    a=np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width,pix.n)[:,:,:3].astype(int)
    ink=(a.min(2)<170)|((a.max(2)-a.min(2))>60)
    for b in boxes[pn]+ex[pn]:
        x0,y0,x1,y1=[int(v) for v in ((b[0]-3)*S,(b[1]-3)*S,(b[2]+3)*S+1,(b[3]+3)*S+1)]
        ink[max(y0,0):max(y1,0),max(x0,0):max(x1,0)]=False
    d=ndimage.binary_dilation(ink,np.ones((5,13)))
    lab,n=ndimage.label(d)
    for i,sl in enumerate(ndimage.find_objects(lab)):
        h=sl[0].stop-sl[0].start;w=sl[1].stop-sl[1].start
        px=int(ink[sl][lab[sl]==i+1].sum())
        if px<60 or h<11 or w<14: continue
        found.append((pn,[round(sl[1].start/S),round(sl[0].start/S),round(sl[1].stop/S),round(sl[0].stop/S)],px))
json.dump(found,open('out/test_v9/ink.json','w'))
print('(c) ink areas outside boxes',len(found),'pages',len({f[0] for f in found}))
