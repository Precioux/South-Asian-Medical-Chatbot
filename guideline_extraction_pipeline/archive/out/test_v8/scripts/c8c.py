import json,re,collections
load=lambda p:[json.loads(l) for l in open(p)]
A={c['chunk_id']:c for c in load('out/chunks_v5_256.jsonl')}; C=load('out/chunks_v6_256.jsonl')
R={r['region_id']:r for r in load('out/map_filled_v8.jsonl')}
nz=lambda s:re.sub(r'\s+',' ',s or '').strip()
new=collections.defaultdict(list)
for c in C:
    if c['type']!='figure': continue
    f=R[c['figure_id']]; ocr=nz(f.get('ocr_text'))
    cap=nz(f.get('caption_text'))
    for line in c['text'].split('\n'):
        gen=re.match(r'Figure in section .*, page \S+$',line)
        # a shown line must be the caption, the generic line, or the text of a text-layer region of this chunk
        src=gen or line==cap or any(re.sub(r'\W','',line).lower() in re.sub(r'\W','',(R[i].get('text') or '')).lower() for i in c['region_ids'] if R[i]['type']!='picture')
        if not src: new['line without text-layer source'].append((c['chunk_id'],f.get('caption_source'),line[:70]))
    if c['text']!=A[c['chunk_id']]['text']: new['changed'].append((c['chunk_id'],c['figure_id'],A[c['chunk_id']]['text'][:100],c['text'][:200],c['flags']))
for k,v in new.items():
    print(k,len(v))
    for x in v: print('  ',x)
