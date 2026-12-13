"""Shared helpers of the independent test. Run from phase2/ with senv python, PYTHONPATH=out/test_v1/libs.
Engines: Poppler (pdftotext -bbox-layout) and pypdfium2. PyMuPDF is NOT used here."""
import json,re,collections,unicodedata,html,csv,ctypes,functools
import pypdfium2 as pdfium, pypdfium2.raw as C
T='out/test_v7/retest2'; V1='out/test_v1'
# the 4 underlined signs verified on the page image: engines read '>' where the page prints >=
UL=[(c['page'],c['glyph'],c['sign'],c['new']) for c in json.load(open('out/fix_v7_work/detect.json'))['cases']]
def _ul(p,x,y):
    return next((u for u in UL if u[0]==p and u[1][0]<=x<=u[1][2] and u[1][1]<=y<=u[1][3]),None)
R=[json.loads(l) for l in open('out/map_filled_v7.jsonl',encoding='utf-8')]
ID={r['region_id']:r for r in R}
PAGE=collections.defaultdict(list)
for r in R: PAGE[r['page']].append(r)
for p in PAGE: PAGE[p].sort(key=lambda r:r['order'])
DOC=pdfium.PdfDocument('../data/source.pdf')
TEXTLIKE=lambda r:r['type'] not in('table','picture','page_background')
box=lambda r:(r['l'],r['t'],r['r'],r['b'])
# Adobe Symbol / Wingdings codes (own table, from the public font encodings)
SYM={0xB7:'•',0x45:'Ε',0xA0:' ',0xAD:'↑',0xAF:'↓',0x62:'β',0xA3:'≤',0x6D:'μ',0xB3:'≥',0xB8:'÷',0xB4:'×',0x7E:'∼',0xBB:'≈',0x2A:'∗',0x77:'ω',0xF0:'',0xFE:'',0x61:'α',0x44:'Δ',0xB1:'±',0xAE:'→',0xAC:'←',0x3E:'>',0x3C:'<',0x2D:'−',0x2B:'+',0x3D:'='}
def fontname(tp,i):
    buf=ctypes.create_string_buffer(256); fl=ctypes.c_int()
    n=C.FPDFText_GetFontInfo(tp.raw,i,buf,256,ctypes.byref(fl))
    return buf.raw[:max(n-1,0)].decode('utf-8','replace')
@functools.lru_cache(maxsize=None)
def chars(p,raw=False):
    """pdfium chars of page p: (ch, x0,y0,x1,y1 (top-left, tight), font, loose box). Rotated pages: not used."""
    pg=DOC[p-1]; W,H=pg.get_size(); tp=pg.get_textpage(); n=tp.count_chars(); out=[]
    i=0
    while i<n:
        u=C.FPDFText_GetUnicode(tp.raw,i); j=i+1
        if 0xD800<=u<0xDC00 and j<n:
            v=C.FPDFText_GetUnicode(tp.raw,j); u=0x10000+((u-0xD800)<<10)+(v-0xDC00); j+=1
        l,b,r,t=tp.get_charbox(i); L=tp.get_charbox(i,loose=True)
        hit=None if raw else _ul(p,(l+r)/2,H-(t+b)/2)
        out.append((hit[3] if hit and chr(u)==hit[2] else chr(u),l,H-t,r,H-b,i,(L[0],H-L[3],L[2],H-L[1])))
        i=j
    return out
@functools.lru_cache(maxsize=None)
def pua_map():
    """PUA char -> decoded, per (page, code): by the font of the char."""
    m={}
    for p in range(1,len(DOC)+1):
        tp=DOC[p-1].get_textpage()
        for c in chars(p):
            o=ord(c[0])
            if 0xF000<=o<=0xF0FF:
                f=fontname(tp,c[5])
                m[(p,o)]=(f,o&0xFF)
    return m
def decode(p,s):
    def one(ch):
        o=ord(ch)
        if 0xF000<=o<=0xF0FF:
            f=pua_map().get((p,o),('',0))[0]
            # v2 change: the four meaningful Wingdings glyphs (checked on the page image)
            if 'ingdings3' in f and o&0xFF==0x8B: return '↑'
            if 'ingdings2' in f and o&0xFF==0x45: return '☛'
            if 'ingdings' in f and 'ingdings2' not in f and 'ingdings3' not in f and o&0xFF in(0xF0,0xFE): return {0xF0:'⇨',0xFE:'☑'}[o&0xFF]
            if 'ymbol' in f: return SYM.get(o&0xFF,ch)
            return '•'   # Wingdings family: bullet-like
        return ch
    return ''.join(map(one,s))
@functools.lru_cache(maxsize=None)
def poppler():
    P=collections.defaultdict(list); p=0; flow=blk=0
    for line in open(f'{V1}/poppler_bbox.html',encoding='utf-8',errors='replace'):
        s=line.strip()
        if s.startswith('<page '): p+=1
        elif s.startswith('<flow'): flow+=1
        elif s.startswith('<block'): blk+=1
        elif s.startswith('<word'):
            m=re.match(r'<word xMin="([\d.\-]+)" yMin="([\d.\-]+)" xMax="([\d.\-]+)" yMax="([\d.\-]+)">(.*)</word>',s)
            a,b,c,d,t=m.groups()
            t=html.unescape(t)
            for u in UL:
                g=u[1]
                if u[0]==p and float(a)-1<=(g[0]+g[2])/2<=float(c)+1 and float(b)-1<=(g[1]+g[3])/2<=float(d)+1: t=t.replace(u[2],u[3],1)
            P[p].append((float(a),float(b),float(c),float(d),t,blk))
    return P
def clean(s):
    """comparison normalisation applied to BOTH sides: NFKC, drop ^ _ marks, soft hyphen, zero-width, pdfium U+FFFE hyphen mark."""
    s=unicodedata.normalize('NFKC',s or '')
    return re.sub(r'[\^_­​‌‍﻿￾\x02]','',s)
NUM=re.compile(r'\d+(?:[.,]\d+)*')
def write_csv(name,header,rows):
    with open(f'{T}/{name}','w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(header); w.writerows(rows)

CARET=re.compile(r'(\d+(?:[.,]\d+)*)\^([+\-−]?\d+)')
def reconcile(missing,extra,mapstrings):
    """cancel differences that only come from a raised run: map a^b = engine "ab" or "a" "b"."""
    missing,extra=collections.Counter(missing),collections.Counter(extra)
    for s in mapstrings:
        for a,b in CARET.findall(s):
            j=a+b
            if extra[j] and missing[a] and missing[b] and (a!=b or missing[a]>1): extra[j]-=1; missing[a]-=1; missing[b]-=1
            elif missing[j] and extra[a] and extra[b]: missing[j]-=1; extra[a]-=1; extra[b]-=1
    return +missing,+extra
