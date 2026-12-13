import sys,random,os; sys.path.insert(0,'out/test_v7/retest/scripts')
from lib import *
from PIL import Image,ImageChops,ImageStat
SEED=20261208
def sq(s): return re.sub(r'[\s•Ε]','',clean(s)).replace('￾','-')
def read(p,b,tight=True):
    """chars whose centre (glyph box) lies in b, in stream order (pdfium)."""
    out=[]
    for c in chars(p):
        cx,cy=(c[1]+c[3])/2,(c[6][1]+c[6][3])/2
        if b[0]-0.3<=cx<=b[2]+0.3 and b[1]-0.3<=cy<=b[3]+0.3: out.append(c[0])
    s=''.join(out)
    for a,b in ((chr(0xfffe),'-'),(chr(2),'-')): s=s.replace(a,b)
    return decode(p,s).replace(chr(0xf095),'•')
def same(a,b): return collections.Counter(sq(a))==collections.Counter(sq(b))
# words
allw=[]
for r in R:
    for w in (r.get('words') or [])+(r.get('words_outside_cells') or [])+[w for c in r.get('cells') or [] for w in c['words']]:
        allw.append((r['region_id'],w))
rng=random.Random(SEED); S=rng.sample(allw,200)
wf=[]
for i,w in S:
    got=read(w[0],w[1:5])
    if not same(got,w[5]): wf.append((w[0],i,w[5],got,w[1:5]))
write_csv('t05_words_sample_failures.csv',['page','region_id','stored','read','box'],wf)
print('word sample 200 (seed',SEED,') fail',len(wf)); [print('  ',x) for x in wf]
# also all words (full, not sample)
allf=[]
for i,w in allw:
    got=read(w[0],w[1:5])
    if not same(got,w[5]): allf.append((w[0],i,w[5],got,w[1:5]))
write_csv('t05_words_all_mismatch.csv',['page','region_id','stored','read','box'],allf)
miss=[x for x in allf if collections.Counter(sq(x[2]))-collections.Counter(sq(x[3]))]
print('ALL words',len(allw),'mismatch',len(allf),'of which stored chars not found in box',len(miss))
for x in miss[:40]: print('  ',x[:4])
# cells
cells=[(r,k,c) for r in R if r['type']=='table' for k,c in enumerate(r['cells'])]
nobox=[(r['page'],r['region_id'],k) for r,k,c in cells if not c['box']]
withbox=[x for x in cells if x[2]['box']]
print('cells',len(cells),'without box',len(nobox),'tables without cell boxes',len({n[1] for n in nobox}))
S=random.Random(SEED+1).sample(withbox,200); cf=[]
for r,k,c in S:
    got=read(r['page'],c['box'])
    if not same(got,c['text']):
        sup=collections.Counter(sq(c['text']))-collections.Counter(sq(got))
        cf.append((r['page'],r['region_id'],c['row'],c['col'],r['grid_source'],str(c['verified']),c['text'],got,'text missing from box' if sup else 'box holds more than the cell text'))
write_csv('t05_cells_sample_failures.csv',['page','table','row','col','grid_source','verified','stored','read_in_box','kind'],cf)
print('cell sample 200 fail',len(cf),collections.Counter((x[4],x[8]) for x in cf)); [print('  ',x[:4],x[4],x[8],'|',x[6][:50],'||',x[7][:70]) for x in cf]
allc=[]
for r,k,c in withbox:
    if r['image_table']: continue
    got=read(r['page'],c['box'])
    if not same(got,c['text']):
        allc.append((r['page'],r['region_id'],c['row'],c['col'],r['grid_source'],str(c['verified']),c['text'],got,'missing' if collections.Counter(sq(c['text']))-collections.Counter(sq(got)) else 'extra'))
write_csv('t05_cells_all_mismatch.csv',['page','table','row','col','grid_source','verified','stored','read_in_box','kind'],allc)
print('all non-image cells with box mismatch',len(allc),collections.Counter((x[4],x[8]) for x in allc))
# geometry
geo=[]
for r in R:
    W,H=DOC[r['page']-1].get_size()
    if r['page'] in (4,5,6,7,8): pass
    def inpage(b,what,tol=1.0):
        if b[0]<-tol or b[1]<-tol or b[2]>W+tol or b[3]>H+tol or b[2]<b[0] or b[3]<b[1]: geo.append((r['page'],r['region_id'],'outside page',what,[round(v,1) for v in b],(round(W),round(H))))
    inpage(box(r),'region')
    for w in (r.get('words') or [])+(r.get('words_outside_cells') or []): inpage(w[1:5],'word')
    if r['type']=='table':
        inpage(r['grid_box'],'grid_box')
        cs=[c for c in r['cells'] if c['box']]
        for c in cs:
            b=c['box']; inpage(b,'cell')
            for w in c['words']: inpage(w[1:5],'word')
            for name,tb,tol in (('grid_box',r['grid_box'],2.0),('l/t/r/b',box(r),2.0)):
                d=max(tb[0]-b[0],tb[1]-b[1],b[2]-tb[2],b[3]-tb[3])
                if d>tol: geo.append((r['page'],r['region_id'],f'cell outside {name}',f"r{c['row']}c{c['col']}",round(d,1),r['grid_source']))
        for a in range(len(cs)):
            for b in range(a+1,len(cs)):
                x,y=cs[a]['box'],cs[b]['box']
                ow=min(x[2],y[2])-max(x[0],y[0]); oh=min(x[3],y[3])-max(x[1],y[1])
                if ow>1.0 and oh>1.0:
                    frac=ow*oh/max(1e-9,min((x[2]-x[0])*(x[3]-x[1]),(y[2]-y[0])*(y[3]-y[1])))
                    geo.append((r['page'],r['region_id'],'cells overlap',f"r{cs[a]['row']}c{cs[a]['col']} x r{cs[b]['row']}c{cs[b]['col']}",f'{ow:.1f}x{oh:.1f}pt frac {frac:.2f}',r['grid_source']))
write_csv('t05_geometry.csv',['page','region_id','problem','what','detail','info'],geo)
print('geometry',collections.Counter(g[2] for g in geo))
for k in ('outside page','cell outside grid_box','cell outside l/t/r/b','cells overlap'):
    G=[g for g in geo if g[2]==k]; print(k,len(G),'regions',sorted({(g[0],g[1]) for g in G})[:60])
big=[g for g in geo if g[2]=='cells overlap' and (float(g[4].split('x')[1].split('pt')[0])>3 and float(g[4].split('x')[0])>3)]
print('overlap >3pt both ways',len(big),collections.Counter((g[0],g[1],g[5]) for g in big))
# figures re-crop
figs=[r for r in R if r.get('figure_class') in('flowchart','photo_ecg_clinical','chart')]
S=random.Random(SEED+2).sample(figs,50); res=[]
for r in S:
    p=r['page']; s=200/72
    b=(r['l']-6,r['t']-6,r['r']+6,r['b']+6)
    full=DOC[p-1].render(scale=s).to_pil().convert('L')
    cl=(max(0,b[0]),max(0,b[1]),min(full.width/s,b[2]),min(full.height/s,b[3]))
    mine=full.crop(tuple(int(round(v*s)) for v in cl))
    saved=Image.open(r['image_png']).convert('L')
    dw,dh=saved.width-mine.width,saved.height-mine.height
    a=mine.resize((200,200),Image.BOX); bb=saved.resize((200,200),Image.BOX)
    d=ImageStat.Stat(ImageChops.difference(a,bb)).mean[0]
    webp=Image.open(r['image_webp']).convert('L')
    dwb=ImageStat.Stat(ImageChops.difference(bb,webp.resize((200,200),Image.BOX))).mean[0]
    res.append((p,r['region_id'],mine.size,saved.size,dw,dh,round(d,2),round(dwb,2)))
res.sort(key=lambda x:-x[6])
write_csv('t05_figure_recrop.csv',['page','region_id','pdfium_size','saved_size','dw','dh','mean_abs_diff_200x200','png_vs_webp_diff'],res)
print('figure recrops 50; max diffs',res[:8]); print('size off by >3px',[x for x in res if abs(x[4])>3 or abs(x[5])>3]); print('median diff',sorted(x[6] for x in res)[25],'max webp diff',max(x[7] for x in res))
