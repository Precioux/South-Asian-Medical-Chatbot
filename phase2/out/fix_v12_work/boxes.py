"""cell boxes for image tables (no text-layer words): Tesseract word boxes aligned, column by column, with the cell texts.
box = union of the matched word boxes (pt, top-left origin); empty cells / cells with no matched word: column band x row band
(row bands from the matched cells of the row); box_source says which. Returns {rid: {(row,col): (box, source)}} and stats."""
import re,json,difflib,csv,collections
S=200/72
def norm(s): return re.sub(r'[^0-9a-z]','',s.lower())
def toks(s): return [n for n in (norm(x) for x in re.sub(r'[\^_*|]',' ',s or '').split()) if n]
def ocr_words(page):
    out=[]
    for i,row in enumerate(csv.reader(open(f'out/fix_v12_work/ocr/p{page:04d}.tsv'),delimiter='\t',quoting=csv.QUOTE_NONE)):
        if i==0 or len(row)<12 or row[0]!='5' or not row[11].strip(): continue
        if float(row[10])<0: continue
        l,t,w,h=(int(x) for x in row[6:10]); out.append(dict(key=(int(row[2]),int(row[3]),int(row[4]),int(row[5])),box=[l/S,t/S,(l+w)/S,(t+h)/S],text=row[11],n=norm(row[11])))
    return sorted([o for o in out if o['n']],key=lambda o:o['key'])
def process1(t,thrf=0.04,minw=2.5):
    gl,gt,gr,gb=t['l'],t['t'],t['r'],t['b']; nc,nr=t['n_cols'],t['n_rows']
    W=[w for w in ocr_words(t['page']) if gl-3<=(w['box'][0]+w['box'][2])/2<=gr+3 and gt-3<=(w['box'][1]+w['box'][3])/2<=gb+3]
    if len(W)<5: return {},dict(reason='too few OCR words',n_words=len(W))
    # column channels
    N=len(W); thr=max(2,int(thrf*N)); xs=[gl+0.5*k for k in range(int((gr-gl)/0.5)+1)]
    cov=[sum(1 for w in W if w['box'][0]<=x<=w['box'][2]) for x in xs]
    x_lo=min(w['box'][0] for w in W); x_hi=max(w['box'][2] for w in W)
    runs=[];s=None
    for x,c in zip(xs,cov):
        if x_lo<x<x_hi and c<=thr:
            if s is None: s=x
            e=x
        elif s is not None: runs.append((s,e)); s=None
    if s is not None: runs.append((s,e))
    runs=[r for r in runs if r[1]-r[0]>=minw]
    if nc>1:
        if len(runs)<nc-1: return {},dict(reason=f'{len(runs)} column channels, need {nc-1}',n_words=N)
        pick=[]
        for r in sorted(runs,key=lambda r:-(r[1]-r[0])):
            if all(abs((r[0]+r[1])/2-(q[0]+q[1])/2)>=15 for q in pick): pick.append(r)
            if len(pick)==nc-1: break
        if len(pick)<nc-1: return {},dict(reason=f'{len(pick)} usable column channels, need {nc-1}',n_words=N)
        runs=sorted(pick)
    cuts=[(a+b)/2 for a,b in runs]
    xb=[gl]+cuts+[gr]
    col_of=lambda w:sum(1 for c in cuts if (w['box'][0]+w['box'][2])/2>c)
    streams=[[w for w in W if col_of(w)==c] for c in range(nc)]
    res={}; matched_cells=0; cellw={}
    for c in range(nc):
        cells=sorted([x for x in t['cells'] if x['col']==c and toks(x['text'])],key=lambda x:(x['row'],x['col']))
        exp=[];owner=[]
        for x in cells:
            for tk in toks(x['text']): exp.append(tk); owner.append((x['row'],x['col']))
        got=[w['n'] for w in streams[c]]
        sm=difflib.SequenceMatcher(None,exp,got,autojunk=False)
        for a,b,n in sm.get_matching_blocks():
            for k in range(n): cellw.setdefault(owner[a+k],[]).append(streams[c][b+k])
    box={}
    for key,ws in cellw.items():
        box[key]=[min(w['box'][0] for w in ws),min(w['box'][1] for w in ws),max(w['box'][2] for w in ws),max(w['box'][3] for w in ws)]
    # row extents
    ymin={};ymax={}
    for x in t['cells']:
        k=(x['row'],x['col'])
        if k in box and x['row_span']==1:
            ymin[x['row']]=min(ymin.get(x['row'],1e9),box[k][1]); ymax[x['row']]=max(ymax.get(x['row'],-1e9),box[k][3])
    def top(r):
        if r not in ymin: return None
        if r==0: return gt
        return (ymax[r-1]+ymin[r])/2 if (r-1) in ymax else None
    def bot(r):
        if r not in ymax: return None
        if r==nr-1: return gb
        return (ymax[r]+ymin[r+1])/2 if (r+1) in ymin else None
    out={}
    for x in t['cells']:
        k=(x['row'],x['col'])
        if k in box: out[k]=(box[k],'ocr_words')
        else:
            r0=x['row'];r1=x['row']+x['row_span']-1; a=top(r0); b=bot(r1)
            if a is not None and b is not None and b>a:
                out[k]=([xb[x['col']],a,xb[min(x['col']+x['col_span'],nc)],b],'row_col_lines')
    # clamp into the grid box
    for k,(b,s) in list(out.items()):
        b=[max(b[0],gl),max(b[1],gt),min(b[2],gr),min(b[3],gb)]
        if b[2]>b[0] and b[3]>b[1]: out[k]=(b,s)
        else: del out[k]
    ne=[x for x in t['cells'] if toks(x['text'])]
    st=dict(n_words=N,cells=len(t['cells']),boxed=len(out),nonempty=len(ne),nonempty_ocr=sum(1 for x in ne if out.get((x['row'],x['col']),(0,''))[1]=='ocr_words'),empty=len(t['cells'])-len(ne),channels=[round(c,1) for c in cuts])
    return out,st
def process(t):
    best=None
    for thrf in (0.02,0.04,0.08,0.12,0.2):
        for minw in (1.5,2.5,4):
            o,st=process1(t,thrf,minw)
            if 'reason' in st: 
                if best is None: best=(o,st)
                continue
            if best is None or 'reason' in best[1] or st['nonempty_ocr']>best[1]['nonempty_ocr']: best=(o,dict(st,thr=thrf,minw=minw))
    return best
if __name__=='__main__':
    for l in open('out/tables_v7.jsonl'):
        t=json.loads(l)
        if any(not c.get('box') for c in t['cells']):
            o,st=process(t); print(t['region_id'],t['page'],st)
