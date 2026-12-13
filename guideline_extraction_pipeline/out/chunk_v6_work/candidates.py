"""Nearby text-layer lines of every figure chunk whose caption_source is heading or section (above, below, and across a page break).  Run from phase2/ (senv)."""
import json,pymupdf,re
L=lambda p:[json.loads(l) for l in open(p,encoding='utf-8')]
F={x['region_id']:x for x in L('out/figures_v3.jsonl')}; C=L('out/chunks_v5_256.jsonl')
d=pymupdf.open('../data/source.pdf')
def lines(p):
    out=[]
    for b in d[p-1].get_text('dict')['blocks']:
        for l in b.get('lines',[]):
            t=''.join(s['text'] for s in l['spans']).strip()
            if t and not re.fullmatch(r'\d{1,3}',t): out.append((round(l['bbox'][1]),round(l['bbox'][3]),t,any(s['flags']&16 or 'Bold' in s['font'] for s in l['spans'] if s['text'].strip())))
    return sorted(out)
fmt=lambda x:f"{x[0]:>4} {'B' if x[3] else ' '} {x[2][:120]}"
ids=[]
for c in C:
    if c['type']=='figure' and F[c['figure_id']].get('caption_source') in('heading','section'): ids.append((c['figure_id'],c['chunk_id']))
print(len(ids),'figures')
for fid,cid in ids:
    f=F[fid]; p=f['page']; H=d[p-1].rect.height; here=lines(p)
    print(f"\n### {fid} p{p} y{round(f['t'])}-{round(f['b'])}/{round(H)} {f['caption_source']} [{f['figure_class']}] {f['caption_text'][:70]!r} {cid}")
    ab=[x for x in here if x[1]<=f['t']+6][-4:]; be=[x for x in here if x[0]>=f['b']-6 and x[0]<H-60][:3]
    for x in ab: print(' A',fmt(x))
    if not ab and p>1:
        for x in [y for y in lines(p-1) if y[0]<d[p-2].rect.height-60][-4:]: print(' P',fmt(x))
    for x in be: print(' b',fmt(x))
    if not be and f['b']>H-200 and p<len(d):
        for x in lines(p+1)[:2]: print(' N',fmt(x))
