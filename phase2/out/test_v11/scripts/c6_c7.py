import json,re,collections,os,unicodedata
R={json.loads(l)['region_id']:json.loads(l) for l in open('out/map_filled_v8.jsonl')}
C=list(map(json.loads,open('out/chunks_v9_256.jsonl')))
norm=lambda s:re.sub(r'[\s\^_\*]','',unicodedata.normalize('NFKC',s or ''))
tb=[c for c in C if c['type']=='table']
bytab=collections.defaultdict(list)
for c in tb: bytab[c['table_id']].append(c)
bad=[];n=0;ncont=0
for tid,cs in bytab.items():
    cs.sort(key=lambda c:c['parts']['part'])
    t=R[tid]
    # all parts consistent
    ofs={c['parts']['of'] for c in cs}
    if ofs!={len(cs)} : bad.append((tid,'parts count',ofs,len(cs)))
    if t.get('show_image_only'): continue
    hdr_src=t if t['header_rows'] else (R[t['header_from']['region_id']] if t.get('header_from') is not None else None)
    hrows=[]
    if hdr_src is not None and hdr_src['header_rows']:
        for r_ in range(hdr_src['header_rows']):
            hrows.append([c['text'] for c in hdr_src['cells'] if c['row']==r_ and c['text'].strip()])
    first_line=cs[0]['text'].split('\n')[0]
    for c in cs:
        if len(cs)>1:
            n+=1
            if c['text'].split('\n')[0]!=first_line: bad.append((tid,c['chunk_id'],'caption differs',c['text'].split('\n')[0][:50],first_line[:50]))
            head=norm(c['text'][:max(2500,0)])
            for hr in hrows:
                miss=[x for x in hr if norm(x) not in head[:len(head)] ]
                if miss: bad.append((tid,c['chunk_id'],'header cell missing',miss[:2]))
        elif t.get('header_from') is not None or (not t['header_rows']):
            ncont+=1
    if t.get('header_from') is not None and not hrows: bad.append((tid,'header_from but no header rows in source'))
    if t.get('continues_from') is not None and t['header_rows']==0 and t.get('header_from') is None: bad.append((tid,'continued, no header, header_from None',t['page']))
print('multi-part chunks checked',n,'bad',len(bad)); 
for b in bad[:30]: print(b)
# is every header cell in the FIRST table-row region (i.e. does the header appear before first body row)? check position of header in part>1
# C7
bi=[]
for c in C:
    if c['show_image_only']:
        t=R[c['table_id']]
        if not os.path.exists('out/'+c['image_path']): bi.append((c['chunk_id'],'no image'))
        for cell in t['cells']:
            if len(cell['text'])>4 and norm(cell['text']) in norm(c['text']): bi.append((c['chunk_id'],'cell text in text',cell['text'][:30]))
        print(c['chunk_id'],repr(c['text']),'search_text cells',len((c.get('search_text') or '').split(';')))
    else:
        if c['type']=='table' and R[c['table_id']].get('show_image_only'): bi.append((c['chunk_id'],'flag mismatch'))
print('C7 bad',bi)
print('show_image_only chunks',sum(c['show_image_only'] for c in C),'print_misaligned flags',sum('print_misaligned' in c['flags'] for c in C))
missing=[(c['chunk_id'],c['image_path']) for c in C if c.get('image_path') and not os.path.exists('out/'+c['image_path'])]
print('missing image files',len(missing),missing[:5],'chunks with image_path',sum(bool(c.get('image_path')) for c in C))
