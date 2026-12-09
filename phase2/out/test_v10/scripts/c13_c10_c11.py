import json,csv,re,collections
C=[json.loads(l) for l in open('out/chunks_v8_256.jsonl')]
M={}
for l in open('out/map_filled_v8.jsonl'):
    r=json.loads(l);M[r['region_id']]=r
MARK='o•▪■➢●❖–-·◦○'
# C13
bad=[];rep=[]
for c in C:
    if c['type'] not in('table','figure'): continue
    lines=c['text'].split('\n')
    nontab=[l for l in lines if l.strip() and not l.startswith('|')]
    for l in nontab:
        s=l.strip().strip('*').strip()
        if s and (re.match(r'^[o•▪■➢●❖◦○·]\s',s) or re.search(r'\s[o•▪■➢●❖◦○·]$',s) or s in 'o•▪■➢●❖'): bad.append((c['chunk_id'],l[:90]))
    cnt=collections.Counter(l.strip().strip('*').strip().lower() for l in nontab)
    for k,v in cnt.items():
        if v>1 and len(k)>3: rep.append((c['chunk_id'],k[:80],v))
    # title appearing also in table rows as a first cell? (heading repeated as a row line)
    if nontab:
        t=nontab[0].strip().strip('*').strip().lower()
        if len(t)>5 and sum(1 for l in lines if l.strip().strip('*').strip().lower()==t)>1 and (c['chunk_id'],t[:80],2) not in rep: rep.append((c['chunk_id'],t[:80],'first line again'))
        if len(nontab)>1 and nontab[-1].strip().strip('*').strip().lower() in [x.strip().strip('*').strip().lower() for x in nontab[:-1]]: rep.append((c['chunk_id'],'last line = earlier line',nontab[-1][:60]))
print('C13 marker-glyph caption/title lines',len(bad),bad)
print('C13 repeated lines',len(rep),rep[:30])
# also text chunks ending with heading repeated
rt=[]
for c in C:
    if c['type']=='text':
        L=[l.strip() for l in c['text'].split('\n') if l.strip()]
        if len(L)>2 and L[-1] in L[:-1] and len(L[-1])>8: rt.append((c['chunk_id'],L[-1][:60]))
print('text chunks whose last line equals an earlier line',len(rt),rt[:15])
# C10
rows=list(csv.DictReader(open('out/id_map_v8.csv')))
old=set(json.loads(l)['chunk_id'] for l in open('out/chunks_v7_256.jsonl')); new=[c['chunk_id'] for c in C]
ns=set(new)
print('C10 rows',len(rows),collections.Counter(r['change'].split(':')[0] for r in rows),'old ids',len(old),'new ids',len(ns),'unique',len(ns)==len(new))
print(' old ids in map',len({r['old_chunk_id'] for r in rows if r['old_chunk_id']}),'== v4 set',{r['old_chunk_id'] for r in rows if r['old_chunk_id']}==old)
kept=[r for r in rows if r['change']!='removed' and r['new_chunk_id']]
print(' kept/modified new ids absent from v5',[r['new_chunk_id'] for r in kept if r['new_chunk_id'] not in ns][:5])
print(' removed ids present in v5',[r['old_chunk_id'] for r in rows if r['change']=='removed' and r['old_chunk_id'] in ns])
print(' v5 ids not in map',sorted(ns-{r['new_chunk_id'] for r in rows})[:10],len(ns-{r['new_chunk_id'] for r in rows}))
print(' removed',[ (r['old_chunk_id'],r['new_chunk_id']) for r in rows if r['change']=='removed'])
print(' new-id==other old id',[r for r in rows if r['new_chunk_id'] and r['old_chunk_id'] and r['old_chunk_id']!=r['new_chunk_id']][:5])
print(' unchanged but old!=new',[r for r in rows if r['change']=='unchanged' and r['old_chunk_id']!=r['new_chunk_id']][:5], ' v4 ids not in map',sorted(old-{r['old_chunk_id'] for r in rows})[:5])
# C11
ref=[r for r in M.values() if r.get('excluded') and 'reference' in str(r.get('exclude_reason'))]
inchunk=set(i for c in C for i in c['region_ids'])
print('C11 reference regions',len(ref),'in a chunk',sum(1 for r in ref if r['region_id'] in inchunk))
pat=re.compile(r'doi[:.\s]|\bet al\b|https?://|www\.|\bJ (Am|Med)|Lancet|N Engl|Circulation\.|\b(19|20)\d\d;\s*\d+|Eur Heart|references?\b|\bPMID',re.I)
hits=[(c['chunk_id'],m.group(0)) for c in C for m in [pat.search(c['text'])] if m]
print('C11 pattern hits',len(hits),hits)
