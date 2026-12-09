import json,re,collections,glob,unicodedata
L=lambda p:[json.loads(l) for l in open(p,encoding='utf-8')]
C=L('out/chunks_v8_256.jsonl');M={r['region_id']:r for r in L('out/map_filled_v8.jsonl')}
F={v:{r['region_id']:r for r in L(f'out/figures_{v}.jsonl')} for v in ('v1','v2','v3','v4')}
# id reuse
hist=collections.defaultdict(set)
for f in sorted(glob.glob('out/chunks_v*_256.jsonl')):
    if 'v8' in f: continue
    for c in L(f): hist[c['chunk_id']].add(f.split('/')[-1][:9])
prev={c['chunk_id'] for c in L('out/chunks_v7_256.jsonl')}
for c in C:
    if c['chunk_id'] not in prev and c['chunk_id'] in hist: print('NEW ID REUSES HISTORIC ID',c['chunk_id'],sorted(hist[c['chunk_id']]))
groups=collections.defaultdict(list)
for c in C:
    if c.get('split_of'): groups[c['split_of']].append(c)
print('groups',len(groups))
tok=lambda s:s.split()
for g,cs in groups.items():
    fl=[ [x for x in c['flags'] if x.startswith('search_split')] for c in cs]
    keys=[k for k in cs[0] if k not in ('chunk_id','text','search_text','embed_text','tokens','embed_tokens','flags') and any(c.get(k)!=cs[0].get(k) for c in cs)]
    print(g,[c['chunk_id'] for c in cs],cs[0]['type'],cs[0]['figure_id'],cs[0]['table_id'],'pages',cs[0]['pdf_pages'],fl,'differing fields',keys,'same text',len({c['text'] for c in cs})==1,'same img',len({c['image_path'] for c in cs})==1,
          'sw',[len(c['search_text'].split()) for c in cs],'et',[c['embed_tokens'] for c in cs],'parts',[c.get('parts') for c in cs][:2])
    print('   errata',[c['errata_ids'] for c in cs],'verified',[c['verified'] for c in cs])
def squash(s): return re.sub(r'[\s;]+','',unicodedata.normalize('NFC',s or ''))
print('--- every figure chunk group vs map text_inside + ocr_text')
byfig=collections.defaultdict(list)
for c in C:
    if c['type']=='figure': byfig[c['figure_id']].append(c)
miss=[]
for fid,cs in byfig.items():
    if fid in (3247,3248): continue
    r=M[fid]; joined=' '.join(c['search_text'] for c in cs); shown=' '.join(c['text'] for c in cs)
    have=collections.Counter(joined.split())+collections.Counter(re.sub(r'\*\*','',shown).split())
    for src,val in (('text_inside',r.get('text_inside')),('ocr_map',r.get('ocr_text')),('ocr_v4',F['v4'].get(fid,{}).get('ocr_text'))):
        if isinstance(val,list): val=' '.join(val)
        if not val: continue
        w=collections.Counter(val.split()); d=w-have
        if d: miss.append((fid,r['page'],cs[0]['chunk_id'],src,sum(d.values()),sum(w.values()),' '.join(list(d)[:15])))
print('missing',len(miss))
for m in miss: print(m)
print('--- exact: joined search_text ends with full v4 ocr')
for fid,cs in byfig.items():
    if fid in (3247,3248): continue
    o=F['v4'].get(fid,{}).get('ocr_text') or ''
    if o and squash(o) not in squash(''.join(c['search_text'] for c in cs)): print('  not contiguous',fid,cs[0]['chunk_id'],len(o.split()))
print('--- p165')
for fid,ids in ((3247,None),(3248,None)):
    cs=byfig[fid]; raw=open(f'out/chunk_v7_work/ocr_p165/{fid}.txt').read()
    full=re.sub(r'(\w)-\n(\w)',r'\1\2',raw).split(); j=' '.join(c['search_text'] for c in cs).split()
    print(fid,[c['chunk_id'] for c in cs],len(full),len(j),full==j,'raw words',len(raw.split()),'hyphen joins',re.findall(r'(\w+)-\n(\w+)',raw))
    for c in cs: print('  ',c['chunk_id'],repr(c['text']),'|',c['search_text'][:90])
print('--- image-only tables')
for t in (3797,3799,6043,6051,9275):
    cs=[c for c in C if c['table_id']==t]; j=squash(''.join(c['search_text']+c['text'] for c in cs))
    cells=[x['text'] for x in M[t]['cells'] if x['text'].strip()]
    print(t,[c['chunk_id'] for c in cs],len(cells),'missing',[x for x in cells if squash(x) not in j])
print('cap flags',[c['chunk_id'] for c in C if any('cap' == x.split('_')[-1] or 'capped' in x or 'trunc' in x for x in c['flags'])])
print('max embed',max(c['embed_tokens'] for c in C))
print('search_text not at end of embed_text',[c['chunk_id'] for c in C if c['search_text'] and not c['embed_text'].endswith(c['search_text'])])
