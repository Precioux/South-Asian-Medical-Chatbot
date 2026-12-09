"""Shared helpers for the v8 fix round. Run from phase2/ with senv python.
Words come from map_filled_v2 (already carries the underlined-sign fix); glyph decode is applied on top. Text is never typed."""
import json,re,collections,sys
import pymupdf as fitz
W='out/fix_v8_work'
PDF=fitz.open('../data/source.pdf')
def load(p): return [json.loads(l) for l in open(p,encoding='utf-8') if l.strip()]
M=load('out/map_filled_v2.jsonl'); BY={r['region_id']:r for r in M}
TAB={t['region_id']:t for t in load('out/tables_v3.jsonl')}
norm=lambda s:re.sub(r'\s+',' ',s or '').strip()
cx=lambda b:(b[0]+b[2])/2; cy=lambda b:(b[1]+b[3])/2
inside=lambda b,box,pad=0:box[0]-pad<=cx(b)<box[2]+pad and box[1]-pad<=cy(b)<box[3]+pad
# glyph decode: printed glyph -> what the text layer words hold
DECODE={('Wingdings3','U+F08B'):('•','↑'),('Wingdings-Regular','U+F0F0'):('•','⇨'),
        ('Wingdings2','U+F045'):('Ε','☛'),('Wingdings-Regular','U+F0FE'):('•','☑')}
def _words():
    PW=collections.defaultdict(list)
    for r in M:
        for kind in ('words','words_outside_cells'):
            for w in r.get(kind) or []: PW[w[0]].append(dict(bbox=w[1:5],text=w[5],orig=w[5],owner=r['region_id'],cell=None))
        for k,c in enumerate(r.get('cells') or []):
            for w in c['words']: PW[w[0]].append(dict(bbox=w[1:5],text=w[5],orig=w[5],owner=r['region_id'],cell=k))
    log=[]
    G=json.load(open(f'{W}/glyphs/all.json'))
    for g in sorted(G,key=lambda g:(g['page'],g['box'][1],g['box'][0])):
        key=(g['font'].split('+')[-1],g['cp'])
        if key not in DECODE: continue
        old,new=DECODE[key]; b=g['box']
        hit=[w for w in PW[g['page']] if w['bbox'][0]-.3<=cx(b)<=w['bbox'][2]+.3 and w['bbox'][1]-.3<=cy(b)<=w['bbox'][3]+.3 and old in w['text']]
        if not hit: log.append(dict(page=g['page'],glyph=key[1],font=key[0],status='NO WORD',box=b)); continue
        w=min(hit,key=lambda w:(w['bbox'][2]-w['bbox'][0])*(w['bbox'][3]-w['bbox'][1]))
        before=w['text']; w['text']=before.replace(old,new,1)
        log.append(dict(page=g['page'],font=key[0],glyph=key[1],box=b,region_id=w['owner'],before=before,after=w['text'],bbox=w['bbox'],status='ok'))
    for p,ws in PW.items():
        ws.sort(key=lambda w:(round(w['bbox'][1]/2),w['bbox'][0],w['text']))
        for i,w in enumerate(ws): w['id']=i
    return PW,log
PW,GLYPHLOG=_words()
def join(ws):
    lines=[]
    for w in sorted(ws,key=lambda w:cy(w['bbox'])):
        if lines and cy(w['bbox'])<lines[-1][0]+0.5*(w['bbox'][3]-w['bbox'][1]): lines[-1][1].append(w)
        else: lines.append([cy(w['bbox']),[w]])
    return [w for _,l in lines for w in sorted(l,key=lambda w:w['bbox'][0])]
def text_of(ws): return norm(' '.join(w['text'] for w in ws))
def build_grid(page,spec,unsuper=()):
    """spec: cols, rows (boundaries, pt), header_rows, merges [[r,c,rs,cs]], moves {id:[r,c]}, exclude [ids], order {"r,c":[ids]}"""
    cols,rows=spec['cols'],spec['rows']; assert cols==sorted(cols) and rows==sorted(rows)
    nr,nc=len(rows)-1,len(cols)-1; words={w['id']:dict(w) for w in PW[page]}
    for i in unsuper: words[i]['text']=words[i]['text'].replace('^','')
    merged={}; cells=[]
    for r,c,rs,cs in spec.get('merges',[]):
        assert r+rs<=nr and c+cs<=nc,('merge outside grid',r,c,rs,cs)
        for i in range(r,r+rs):
            for j in range(c,c+cs):
                assert (i,j) not in merged,('overlapping merges',i,j); merged[(i,j)]=(r,c)
        cells.append(dict(row=r,col=c,row_span=rs,col_span=cs))
    cells+=[dict(row=i,col=j,row_span=1,col_span=1) for i in range(nr) for j in range(nc) if (i,j) not in merged]
    cells.sort(key=lambda c:(c['row'],c['col']))
    at={(i,j):k for k,c in enumerate(cells) for i in range(c['row'],c['row']+c['row_span']) for j in range(c['col'],c['col']+c['col_span'])}
    for c in cells: c['box']=[cols[c['col']],rows[c['row']],cols[c['col']+c['col_span']],rows[c['row']+c['row_span']]]; c['words']=[]
    moves={int(k):v for k,v in spec.get('moves',{}).items()}; ex=set(spec.get('exclude',[]))
    box=[cols[0],rows[0],cols[-1],rows[-1]]
    for i,w in words.items():
        if i in ex: continue
        if i in moves: cells[at[tuple(moves[i])]]['words'].append(w)
        elif inside(w['bbox'],box):
            for c in cells:
                if inside(w['bbox'],c['box']): c['words'].append(w); break
    for c in cells:
        key=f"{c['row']},{c['col']}"; o=spec.get('order',{}).get(key)
        if o:
            d={w['id']:w for w in c['words']}; assert sorted(o)==sorted(d),('order list must name exactly the words of cell',key,sorted(d))
            c['words']=[d[i] for i in o]
        else: c['words']=join(c['words'])
        c['text']=text_of(c['words'])
    assert 0<=spec['header_rows']<=nr
    return dict(box=box,n_rows=nr,n_cols=nc,header_rows=spec['header_rows'],cells=cells)
def rule_lines(page,box,pad=8):
    """ruling lines drawn near box: x positions of vertical, y positions of horizontal."""
    xs,ys=[],[]
    for d in PDF[page-1].get_drawings():
        r=d['rect']
        if r.x1<box[0]-pad or r.x0>box[2]+pad or r.y1<box[1]-pad or r.y0>box[3]+pad: continue
        if r.width<2 and r.height>6: xs.append((round((r.x0+r.x1)/2,1),round(r.y0),round(r.y1)))
        elif r.height<2 and r.width>6: ys.append((round((r.y0+r.y1)/2,1),round(r.x0),round(r.x1)))
    return sorted(set(xs)),sorted(set(ys))
def render(page,clip,path,cells=(),maxpx=1900,color=(220,0,0),labels=True):
    from PIL import Image,ImageDraw
    pg=PDF[page-1]; clip=fitz.Rect(*clip)&pg.rect
    z=min(maxpx/clip.width,maxpx/clip.height,5)
    pm=pg.get_pixmap(matrix=fitz.Matrix(z,z),clip=clip)
    im=Image.frombytes('RGB',(pm.width,pm.height),pm.samples); d=ImageDraw.Draw(im)
    for c in cells:
        b=c['box']
        if not b: continue
        d.rectangle([(b[0]-clip.x0)*z,(b[1]-clip.y0)*z,(b[2]-clip.x0)*z,(b[3]-clip.y0)*z],outline=color,width=2)
        if labels: d.text(((b[0]-clip.x0)*z+3,(b[1]-clip.y0)*z+2),f"{c['row']},{c['col']}",fill=(0,0,220))
    im.save(path)
