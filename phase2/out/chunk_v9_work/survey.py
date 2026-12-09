import json,re,pymupdf,collections
C=[json.loads(l) for l in open('out/chunks_v8_256.jsonl')]
M={r['region_id']:r for r in map(json.loads,open('out/map_filled_v8.jsonl'))}
d=pymupdf.open('../data/source.pdf')
def bold(r):
    s=[sp for b in d[r['page']-1].get_text('dict',clip=pymupdf.Rect(r['l'],r['t'],r['r'],r['b']))['blocks'] for l in b.get('lines',[]) for sp in l['spans'] if sp['text'].strip()]
    n=sum(len(x['text']) for x in s); return n and sum(len(x['text']) for x in s if x['flags']&16 or 'Bold' in x['font'])/n>0.8
T=collections.defaultdict(list)
for c in C:
    if c['type']=='table': T[c['table_id']].append(c)
for tid in sorted(T,key=lambda t:(M[t]['page'],M[t]['t'])):
    r=M[tid]; cs=T[tid]; c=cs[0]
    lines=c['text'].split('\n'); k=next((i for i,l in enumerate(lines) if l.startswith('|')),len(lines))
    pre=[l for l in lines[:k] if l.strip()]
    hdr=lines[k][:90] if k<len(lines) else ''
    above=sorted([x for x in M.values() if x['page']==r['page'] and x['b']<=r['t']+4 and not x['excluded'] and x['type'] not in('table','picture','page_footer','page_header') and (x.get('text') or '').strip() and not x.get('in_table') and x.get('parent_id') is None],key=lambda x:-x['b'])[:4]
    print(f"\n## T{tid} p{r['page']} s{r['section_number']} n={len(cs)} top={round(r['t'])} hf={r.get('header_from')} {c['chunk_id'][:3]}..{c['chunk_id'][-4:]}")
    print('  PRE:',[p[:90] for p in pre] or '-', '\n  HDR:',hdr)
    for x in above: print(f"   ^{x['region_id']} {x['type'][:7]} {'B' if bold(x) else ' '} gap={round(r['t']-x['b'])} {'' if x['section_number']==r['section_number'] else '[other sec]'} {x['text'][:100]}")
