import json,re,unicodedata,pymupdf,sys
sys.path.insert(0,'..')
from build_unified import decode
L=lambda p:[json.loads(l) for l in open(p,encoding='utf-8')]
M={r['region_id']:r for r in L('out/map_filled_v8.jsonl')}
C=L('out/chunks_v9_256.jsonl'); doc=pymupdf.open('../data/source.pdf')
def n(s): return re.sub(r'[\s\^_\*•▪●■❖➢☛]','',unicodedata.normalize('NFKC',s))
PT={}
def pt(p):
    if p not in PT:
        t=doc[p-1].get_text()
        PT[p]=n(t)
    return PT[p]
done=set()
for c in C:
    if c['type']!='table' or c['table_id'] in done: continue
    done.add(c['table_id'])
    p=M[c['table_id']]['page']
    for l in c['text'].split('\n'):
        if l.startswith('|') or l.startswith('See the table'): break
        s=l.strip().strip('*').strip()
        if not s: continue
        s=s.replace(' (continued)','')
        s=re.sub(r'^[-–+]\s*','',s)
        hit=[q for q in range(max(1,p-4),p+1) if all(n(x) in pt(q) for x in s.split('; '))]
        if not hit: print(c['table_id'],p,c['chunk_id'],repr(s[:160]))
