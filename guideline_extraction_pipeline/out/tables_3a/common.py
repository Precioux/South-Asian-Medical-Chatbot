"""Shared helpers for step 3a (run with senv python from phase2/)."""
import json,sys,re,os
sys.path.insert(0,'.'); sys.path.append('out/tables_3a/libs')
import fitz
import fix_text
ROOT='out/tables_3a'
PDF=fitz.open('../data/source.pdf')
_regs=None
def regions():
    global _regs
    if _regs is None:
        _regs={}
        for l in open('out/page_text_v5.jsonl'):
            r=json.loads(l); _regs[r['region_id']]=r
    return _regs
_pw={}
def page_words(p):
    """All text-layer words of page p, decoded (Symbol) and with ^/_ markers (same rule as fix_v4/v5), plus words
    PyMuPDF's words-API misses (rawdict). Each: (x0,y0,x1,y1,text)."""
    if p in _pw: return _pw[p]
    pg=PDF[p-1]; orig=fix_text.api_words(pg); chars=fix_text.rawdict_chars(pg)
    aug=[(w[0],w[1],w[2],w[3],fix_text.augment_word(w[:4],w[4],chars)) for w in orig]
    extra=[w for w in fix_text.find_missing_words(chars,orig) if w[4].strip('�')]
    _pw[p]=aug+[(w[0],w[1],w[2],w[3],w[4]) for w in extra]
    return _pw[p]
def table_box(rid,pad=2):
    r=regions()[rid]; return (r['l']-pad,r['t']-pad,r['r']+pad,r['b']+pad)
def table_words(rid):
    """Words (with ids) whose centre lies in the table box."""
    r=regions()[rid]; x0,t,x1,b=table_box(rid)
    out=[]
    for w in page_words(r['page']):
        cx,cy=(w[0]+w[2])/2,(w[1]+w[3])/2
        if x0<=cx<=x1 and t<=cy<=b: out.append(w)
    out.sort(key=lambda w:(round(w[1]/2),w[0]))
    return [dict(id=i,bbox=[round(v,2) for v in w[:4]],text=w[4]) for i,w in enumerate(out)]
def norm(s): return re.sub(r'\s+',' ',(s or '').replace(' ',' ').replace(' ',' ').replace('\xa0',' ')).strip()
NUM=re.compile(r'\d+(?:[.,]\d+)?')
