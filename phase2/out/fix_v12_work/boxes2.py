"""cell boxes for image tables (no text-layer words). Tesseract 5.5.4 word boxes (eng, psm 6, 200 dpi page render); each non-empty cell is
located by following its tokens along an OCR line and down the wrapped lines (left edge aligned), in row-major order, y never above the
previous row (words used once). box = union of the matched words ('ocr_words'). Empty cells and cells with no match: column band x row band
('row_col_lines'; bands from the matched cells). Everything clamped into the table box."""
import re,json,csv,collections
from boxes import ocr_words,norm,toks,S
def crop_words(t,src):
    f=f"out/fix_v12_work/ocr2/t{t['region_id']}_{src}"
    x0,y0=json.load(open(f+'.off')); out=[]
    for i,row in enumerate(csv.reader(open(f+'.tsv'),delimiter='\t',quoting=csv.QUOTE_NONE)):
        if i==0 or len(row)<12 or row[0]!='5' or not row[11].strip() or float(row[10])<0: continue
        l,tp,w,h=(int(x) for x in row[6:10]); Z=2
        out.append(dict(key=(int(row[2]),int(row[3]),int(row[4]),int(row[5])),box=[(x0+l/Z)/S,(y0+tp/Z)/S,(x0+(l+w)/Z)/S,(y0+(tp+h)/Z)/S],text=row[11],n=norm(row[11])))
    return sorted([o for o in out if o['n']],key=lambda o:o['key'])
def locate1(t,src='page'):
    gl,gt,gr,gb=t['l'],t['t'],t['r'],t['b']; nc,nr=t['n_cols'],t['n_rows']
    # 1. a ruled grid whose line count matches the table: every cell = its rectangle between the ruling lines
    try:
        from lines import detect
        rr,cc=detect(t)
        if len(rr)==nr+1 and len(cc)==nc+1:
            out={}
            for c in t['cells']:
                b=[cc[c['col']],rr[c['row']],cc[min(c['col']+c['col_span'],nc)],rr[min(c['row']+c['row_span'],nr)]]
                b=[max(b[0],gl),max(b[1],gt),min(b[2],gr),min(b[3],gb)]
                if b[2]>b[0] and b[3]>b[1]: out[(c['row'],c['col'])]=(b,'ruled_lines')
            if len(out)==len(t['cells']): return out,dict(n_words=0,cells=len(t['cells']),boxed=len(out),nonempty=sum(1 for c in t['cells'] if toks(c['text'])),nonempty_ocr=0,empty=0,ruled=True)
    except ImportError: pass
    W=[w for w in (ocr_words(t['page']) if src=='page' else crop_words(t,src)) if gl-3<=(w['box'][0]+w['box'][2])/2<=gr+3 and gt-3<=(w['box'][1]+w['box'][3])/2<=gb+3]
    used=set(); idx=lambda w:id(w)
    byline=collections.defaultdict(list)
    for w in W: byline[w['key'][:3]].append(w)
    for k in byline: byline[k].sort(key=lambda w:w['key'])
    lines=sorted(byline.values(),key=lambda ws:(min(w['box'][1] for w in ws)))
    # words in a line are also split by cell gaps; use all words of a line in order
    def follow(start,T,k0):
        """chain from word `start` that matched T[k0]; returns (words, matched tokens)"""
        got=[start]; k=k0; cur=start; first=start
        while True:
            # same line continuation
            ln=byline[cur['key'][:3]]; pos=ln.index(cur); moved=False
            for step in (1,2):
                if k+1<len(T) and pos+step<len(ln):
                    nw=ln[pos+step]
                    if nw['n']==T[k+1] and id(nw) not in used and nw['box'][0]-cur['box'][2]<25:
                        got.append(nw); k+=1; cur=nw; moved=True; break
            if moved: continue
            if k+1>=len(T): break
            # wrapped line: first word of a later line whose left edge aligns with the cell's first word
            lh=cur['box'][3]-cur['box'][1]; best=None
            for w in W:
                if id(w) in used or w in got: continue
                if w['n']!=T[k+1]: continue
                dy=w['box'][1]-cur['box'][3]
                if -1<=dy<=1.2*lh+2 and abs(w['box'][0]-first['box'][0])<=10:
                    if best is None or dy<best[0]: best=(dy,w)
            if best is None: break
            got.append(best[1]); k+=1; cur=best[1]
        return got,k-k0+1
    box={};floor=-1e9; rowtop={}
    cells=sorted(t['cells'],key=lambda c:(c['row'],c['col']))
    prev_row=None; row_y0=[]
    for c in cells:
        if c['row']!=prev_row:
            if row_y0: floor=max(floor,max(row_y0)-2)
            row_y0=[]; prev_row=c['row']
        T=toks(c['text'])
        if not T: continue
        best=None
        for use_floor in (True,False):
            for w in W:
                if id(w) in used or (use_floor and w['box'][1]<floor): continue
                for k0 in (0,1):
                    if k0<len(T) and w['n']==T[k0]:
                        got,m=follow(w,T,k0)
                        sc=m/len(T)
                        if best is None or sc>best[0]+1e-9 or (abs(sc-best[0])<1e-9 and w['box'][1]<best[1][0]['box'][1]-1): best=(sc,got,m)
                        break
            if best and best[0]>=0.5: break
            best=None
        if best and best[0]>=0.5:
            for w in best[1]: used.add(id(w))
            ws=best[1]; box[(c['row'],c['col'])]=[min(w['box'][0] for w in ws),min(w['box'][1] for w in ws),max(w['box'][2] for w in ws),max(w['box'][3] for w in ws)]
            if c['row_span']==1 and box[(c['row'],c['col'])][1]>=floor-3: row_y0.append(box[(c['row'],c['col'])][3])
    # consistency: a located cell must start near the other cells of its row (median top of the row)
    import statistics
    rows=collections.defaultdict(list)
    for c in t['cells']:
        k=(c['row'],c['col'])
        if k in box and c['row_span']==1: rows[c['row']].append((k,box[k][1]))
    for r,v in rows.items():
        if len(v)>=3:
            med=statistics.median(y for _,y in v)
            for k,y in v:
                if abs(y-med)>30: box.pop(k)
    # bands
    ymin={};ymax={};xmin=collections.defaultdict(list);xmax=collections.defaultdict(list)
    for c in t['cells']:
        k=(c['row'],c['col'])
        if k in box and c['row_span']==1:
            ymin[c['row']]=min(ymin.get(c['row'],1e9),box[k][1]); ymax[c['row']]=max(ymax.get(c['row'],-1e9),box[k][3])
        if k in box and c['col_span']==1: xmin[c['col']].append(box[k][0]); xmax[c['col']].append(box[k][2])
    cx0={c:min(v) for c,v in xmin.items()}; cx1={c:max(v) for c,v in xmax.items()}
    xl={};xr={}
    for c in range(nc):
        xl[c]=gl if c==0 else ((cx1[c-1]+cx0[c])/2 if (c-1 in cx1 and c in cx0) else None)
        xr[c]=gr if c==nc-1 else ((cx1[c]+cx0[c+1])/2 if (c in cx1 and c+1 in cx0) else None)
    def top(r):
        if r not in ymin: return None
        return gt if r==0 else ((ymax[r-1]+ymin[r])/2 if r-1 in ymax else None)
    def bot(r):
        if r not in ymax: return None
        return gb if r==nr-1 else ((ymax[r]+ymin[r+1])/2 if r+1 in ymin else None)
    out={}
    for c in t['cells']:
        k=(c['row'],c['col'])
        if k in box: out[k]=(box[k],'ocr_words'); continue
        if toks(c['text']): continue
        a=top(c['row']); b=bot(c['row']+c['row_span']-1); x0=xl.get(c['col']); x1=xr.get(min(c['col']+c['col_span'],nc)-1)
        if None not in (a,b,x0,x1) and b>a and x1>x0: out[k]=([x0,a,x1,b],'row_col_lines')
    for k,(b,s) in list(out.items()):
        b=[max(b[0],gl),max(b[1],gt),min(b[2],gr),min(b[3],gb)]
        if b[2]>b[0] and b[3]>b[1]: out[k]=(b,s)
        else: del out[k]
    ne=[c for c in t['cells'] if toks(c['text'])]
    st=dict(n_words=len(W),cells=len(t['cells']),boxed=len(out),nonempty=len(ne),nonempty_ocr=sum(1 for c in ne if out.get((c['row'],c['col']),(0,''))[1]=='ocr_words'),empty=len(t['cells'])-len(ne))
    return out,st
def locate(t):
    best=None
    for src in ('page','psm4','psm11'):
        try: o,st=locate1(t,src)
        except FileNotFoundError: continue
        if best is None or (st.get('ruled') and not best[1].get('ruled')) or (not best[1].get('ruled') and (st['nonempty_ocr'],st['boxed'])>(best[1]['nonempty_ocr'],best[1]['boxed'])): best=(o,dict(st,src=src))
        if st.get('ruled'): break
    return best
if __name__=='__main__':
    tot=collections.Counter()
    for l in open('out/tables_v7.jsonl'):
        t=json.loads(l)
        if any(not c.get('box') for c in t['cells']):
            o,st=locate(t); print(t['region_id'],t['page'],st); tot.update(st)
    print(tot)
