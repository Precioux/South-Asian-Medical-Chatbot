import json,re,random,collections
C=list(map(json.loads,open('out/chunks_v4_256.jsonl')))
a={json.loads(l)['region_id']:json.loads(l) for l in open('out/figures_v1.jsonl')}
b={json.loads(l)['region_id']:json.loads(l) for l in open('out/figures_v2.jsonl')}
R={json.loads(l)['region_id']:json.loads(l) for l in open('out/map_filled_v6.jsonl')}
fc=[c for c in C if c['type']=='figure']
bad=collections.defaultdict(list)
for c in fc:
    f=R[c['figure_id']]
    cap=f['caption_text']
    gen=re.match(r'Figure in section \d+ \(.*\), page \d+$',c['text'])
    if not (c['text']==cap or gen or c['text'].startswith((cap or '#######')[:20])): bad['text not caption/generic'].append((c['chunk_id'],c['text'][:60],(cap or '')[:40]))
    ot=(b[c['figure_id']].get('ocr_text') or '')
    if ot and len(ot)>20 and ot[:40] in c['text']: bad['ocr in text'].append(c['chunk_id'])
    s=c.get('search_text') or ''
    if re.search(r'<\|',s): bad['raw token'].append(c['chunk_id'])
    if re.search(r'</?[A-Za-z][^>]*>',s): bad['html'].append(c['chunk_id'])
    if '\n' in s or '\r' in s: bad['newline'].append(c['chunk_id'])
    if re.search(r'\\[A-Za-z]+|\$|\*\*',s): bad['latex/md'].append((c['chunk_id'],re.findall(r'\\[A-Za-z]+|\$|\*\*',s)[:3]))
    w=s.split()
    # repeated runs: any n-gram (n=3..8) repeated >=4 times consecutively
    for n in (1,2,3,4,5,6,8):
        run=1
        for i in range(n,len(w)-n+1,n):
            if w[i:i+n]==w[i-n:i]: run+=1
            else: run=1
            if run>=4: bad['repeat'].append((c['chunk_id'],n,' '.join(w[i:i+n])[:40])); break
        else: continue
        break
    # same word 6+ times consecutively
for k,v in bad.items(): print(k,len(v),v[:6])
print('figure chunks',len(fc))
# v1 vs v2 examples
ch=[i for i in a if a[i].get('ocr_text')!=b[i].get('ocr_text')]
random.seed(20261208)
for i in random.sample(ch,10):
    x=a[i]['ocr_text'] or ''; y=b[i]['ocr_text'] or ''
    import difflib
    sm=difflib.SequenceMatcher(None,x,y,autojunk=False); rem=[];add=[]
    for op,i1,i2,j1,j2 in sm.get_opcodes():
        if op in('delete','replace'): rem.append(x[i1:i2][:60])
        if op in('insert','replace'): add.append(y[j1:j2][:30])
    print('--',i,'p',a[i]['page'],len(x),'->',len(y),'| removed:',[r for r in rem if r.strip()][:5],'| added:',add[:4])
# semantic noise check: numbers lost
lostnum=[]
for i in ch:
    x=a[i]['ocr_text'] or ''; y=b[i]['ocr_text'] or ''
    nx=collections.Counter(re.findall(r'\d+(?:\.\d+)?',re.sub(r'<\|.*?\|>','',x))); ny=collections.Counter(re.findall(r'\d+(?:\.\d+)?',y))
    d=nx-ny
    # numbers beyond repetition loops
    if d and any(ny[k]==0 for k in d): lostnum.append((i,{k:v for k,v in d.items() if ny[k]==0}))
print('figures where a number disappears entirely from v2 ocr_text:',len(lostnum),lostnum[:15])
