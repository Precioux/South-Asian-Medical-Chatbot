"""Step 8 part 1: clean figure OCR text; write figures_v2.jsonl and chunks_v3_256.jsonl (run from phase2/, senv, BGE_M3_DIR set).
usage: make_v3.py [outdir]   (default out; refuses to overwrite). Inputs: out/figures_v1.jsonl, out/chunks_v2_256.jsonl.
Only search_text / embed_text / embed_tokens of figure chunks change (and of one image-only table chunk whose search_text alone made
embed_text 609 tokens: capped the same way). ids, text, regions, boxes all stay."""
import sys,os,json,re,collections
os.environ.setdefault('USE_TF','0'); os.environ.pop('HF_TOKEN',None)
from transformers import AutoTokenizer
OUT=sys.argv[1] if len(sys.argv)>1 else 'out'; CAP=512
for f in ('figures_v2.jsonl','chunks_v3_256.jsonl'):
    if OUT=='out': assert not os.path.exists(f'{OUT}/{f}'),f
os.makedirs(OUT,exist_ok=True)
TOK=AutoTokenizer.from_pretrained(os.environ['BGE_M3_DIR'])
ntok=lambda s:len(TOK(s,add_special_tokens=False)['input_ids']) if s else 0
load=lambda p:[json.loads(l) for l in open(p,encoding='utf-8') if l.strip()]
LATEX={r'\geq':'>=',r'\leq':'<=',r'\times':'x',r'\pm':'+/-',r'\min':'min',r'\Delta':'Delta',r'\beta':'beta',r'\circ':'°',r'\downarrow':'down',r'\uparrow':'up',
       r'\leftarrow':'<-',r'\rightarrow':'->',r'\frac':'',r'\left':'',r'\right':'',r'\mu':'mu',r'\%':'%'}
def clean_ocr(s):
    if not s: return ''
    s=re.sub(r'<\|ref_start\|>.*?<\|ref_end\|>','',s,flags=re.S)           # raw model tokens with their label
    s=re.sub(r'<\|box_start\|>.*?<\|box_end\|>','',s,flags=re.S)          # and their coordinates
    s=re.sub(r'<\|[^|>]*\|>','',s)                                          # any other raw token
    s=re.sub(r'<br\s*/?>','\n',s); s=re.sub(r'</?[A-Za-z][^>]*>','',s)      # html markup
    s=re.sub(r'\\(?:mathrm|mathbb|text|mathbf|operatorname)\s*\{([^{}]*)\}',r'\1',s)
    for k,v in LATEX.items(): s=s.replace(k,v)
    s=re.sub(r'\\\(|\\\)|\\\[|\\\]','',s); s=re.sub(r'\$','',s)
    s=re.sub(r'\^\{([^{}]*)\}',r'^\1',s); s=re.sub(r'_\{([^{}]*)\}',r'_\1',s)
    s=re.sub(r'[\u3000-\u303f\u3400-\u9fff\uff00-\uffef]+',' ',s)                 # stray CJK ideographs / punctuation (OCR noise in an English document)
    s=re.sub(r'\\[A-Za-z]+',' ',s)                                         # remaining latex commands
    s=re.sub(r'^\s*#{1,6}\s*','',s,flags=re.M); s=s.replace('**','').replace('|',' ')
    lines=[re.sub(r'^\s*(?:[-*•]\s+)','',l) for l in s.split('\n')]
    # repeated lines: key ignores case, spaces, a leading number "12." and punctuation; first occurrence kept
    seen=set(); out=[]
    for l in lines:
        for seg in re.split(r'(?<=[\w)])\s+(?=\d{1,5}[.)-]\s+[A-Za-z])',l):   # numbered items run together on one line
            seg=seg.strip()
            if not seg: continue
            key=re.sub(r'[^a-z0-9]+','',re.sub(r'^\d{1,5}[.)-]\s*','',seg.lower()))
            if not key or key in seen: continue
            seen.add(key); out.append(seg)
    w=' '.join(out).split()
    # repeated runs of words: a block of k words repeated right after itself (k up to 60) -> keep the first
    changed=True
    while changed:
        changed=False
        for k in range(1,61):
            i=0; r=[]
            while i<len(w):
                if i+2*k<=len(w) and w[i:i+k]==w[i+k:i+2*k]:
                    j=i+k
                    while j+k<=len(w) and w[j:j+k]==w[i:i+k]: j+=k
                    r+=w[i:i+k]; i=j; changed=True
                else: r.append(w[i]); i+=1
            w=r
    return ' '.join(w)
def cap(parts,room):
    """parts in priority order; keep whole words until the token budget is used"""
    txt=' '.join(p for p in parts if p).strip()
    if ntok(txt)<=room: return txt,False
    ws=txt.split(); lo,hi=0,len(ws)
    while lo<hi:
        m=(lo+hi+1)//2
        if ntok(' '.join(ws[:m]))<=room: lo=m
        else: hi=m-1
    return ' '.join(ws[:lo]),True
if __name__=='__main__':
    F=load(f'{OUT}/figures_v1.jsonl'); nfig=0
    with open(f'{OUT}/figures_v2.jsonl','w',encoding='utf-8') as f:
        for r in F:
            o=r.get('ocr_text'); n=clean_ocr(o) if o else o
            if o and n!=o: nfig+=1
            r2=dict(r); 
            if 'ocr_text' in r2: r2['ocr_text']=n; r2['ocr_text_raw_len']=len(o or '')
            f.write(json.dumps(r2,ensure_ascii=False,separators=(',',':'))+'\n')
    FG={r['region_id']:r for r in load(f'{OUT}/figures_v2.jsonl')}; nz=lambda s:re.sub(r'\s+',' ',s or '').strip()
    C=load(f'{OUT}/chunks_v2_256.jsonl'); rows=[]; changed=0
    with open(f'{OUT}/chunks_v3_256.jsonl','w',encoding='utf-8') as f:
        for c in C:
            c0=dict(c)
            if c['type']=='figure':
                p=FG[c['figure_id']]
                ch=f"Chapter {c['chapter']} > " if c['chapter'] else ''
                head=f"{ch}{c['section']}\n{c['text']}"
                room=CAP-ntok(head)-1
                s,capped=cap([nz(p.get('text_inside')),nz(p.get('ocr_text'))],room)
                c['search_text']=s
                c['embed_text']=head+(f"\n{s}" if s else '')
                c['embed_tokens']=ntok(c['embed_text'])
                if capped: c['flags']=c['flags']+['search_text_capped']
            elif c['embed_tokens']>CAP:
                head=c['embed_text'][:len(c['embed_text'])-len(c['search_text'])-1] if c['search_text'] else c['embed_text']
                s,_=cap([c['search_text']],CAP-ntok(head)-1)
                c['search_text']=s; c['embed_text']=head+(f"\n{s}" if s else ''); c['embed_tokens']=ntok(c['embed_text']); c['flags']=c['flags']+['search_text_capped']
            if c!=c0: changed+=1
            rows.append((c0,c)); f.write(json.dumps(c,ensure_ascii=False,separators=(',',':'))+'\n')
    json.dump(dict(figures_ocr_changed=nfig,chunks_changed=changed),open(f'{OUT}/make_v3_info.json' if OUT!='out' else 'out/chunk_v3_work/make_v3_info.json','w'))
    print('figures with changed ocr_text',nfig,'chunks changed',changed)
