"""Checks of out/chunks_v5_256.jsonl against out/map_filled_v7.jsonl -> out/chunk_v5_work/report.json, report.md  (senv, run from phase2/)"""
import json,re,collections,statistics,sys
load=lambda p:[json.loads(l) for l in open(p,encoding='utf-8') if l.strip()]
M={r['region_id']:r for r in load('out/map_filled_v7.jsonl')}; C=load('out/chunks_v5_256.jsonl')
nz=lambda s:re.sub(r'\s+',' ',s or '').strip()
TARGET,MAX=256,384; rep={}; L=[]
live={i:r for i,r in M.items() if not r['excluded']}
# 1 regions
inchunk=collections.defaultdict(list)
for c in C:
    for rid in c['region_ids']: inchunk[rid].append(c['chunk_id'])
missing=[i for i in live if i not in inchunk]; rep['regions_not_in_any_chunk']=missing
exc=[i for i in inchunk if i not in live]; rep['excluded_or_unknown_regions_in_chunks']=exc
# 2 words
text_words=collections.Counter(); 
for c in C:
    if c['type']=='text':
        for w in c['words']: text_words[(w[0],w[6])]+=1
tab_chunks=collections.defaultdict(list); fig_chunks=collections.defaultdict(list); holder={}
for c in C:
    if c['type']=='table': tab_chunks[c['table_id']].append(c)
    if c['type']=='figure': fig_chunks[c['figure_id']].append(c)
    for rid in c['region_ids']: holder.setdefault(rid,[]).append(c)
miss_text=[];search_only=collections.Counter();tot=0
for i,r in live.items():
    if r['type'] in('table','picture'): continue
    ws=r.get('words') or []; tot+=len(ws)
    cs=holder.get(i,[])
    if any(c['type']=='text' for c in cs):
        for w in ws:
            if text_words[(i,w[5])]<=0: miss_text.append((r['page'],i,w[5]))
    elif any(c['type']=='figure' for c in cs): search_only['figure child text (search_text only)']+=len(ws)
    elif any(c['type']=='table' for c in cs):
        ct=' '.join(c['text']+' '+c['search_text'] for c in cs if c['type']=='table'); ctn=nz(ct)
        for w in ws:
            if w[5] not in ctn: miss_text.append((r['page'],i,w[5]))
        search_only['table child text (in table chunk)']+=len(ws)
    else: miss_text+= [(r['page'],i,w[5]) for w in ws]
rep['text_region_words_total']=tot; rep['text_region_words_missing_from_chunks']=len(miss_text); rep['missing_examples']=miss_text[:20]
cell_miss=[]; img_only=0
for i,r in live.items():
    if r['type']!='table': continue
    cs=tab_chunks[i]; full=' '.join(c['text'] for c in cs); srch=' '.join(c['search_text'] for c in cs)
    esc=lambda s:s.replace('|','\\|')
    for cell in r['cells']:
        t=nz(cell['text'])
        if not t: continue
        if any(c['show_image_only'] for c in cs):
            img_only+=1
            if t not in srch: cell_miss.append((r['page'],i,cell['row'],cell['col'],'image-only: not in search_text'))
        elif esc(t) not in full: cell_miss.append((r['page'],i,cell['row'],cell['col'],t[:40]))
rep['table_cells_missing']=cell_miss[:30]; rep['table_cells_missing_n']=len(cell_miss); rep['cells_of_show_image_only_tables_in_search_text_only']=img_only
rep['words_outside_cells_regions']=[i for i,r in live.items() if r.get('words_outside_cells')]
# 3 sizes
over=[(c['chunk_id'],c['type'],c['tokens'],c['flags'],c['pdf_pages']) for c in C if c['tokens']>MAX]
rep['over_max']=over
rep['embed_over_max']=[(c['chunk_id'],c['type'],c['embed_tokens']) for c in C if c['embed_tokens']>MAX]
# 4 sections
cross=[]
for c in C:
    secs={(M[r]['chapter'],M[r]['section_number'],M[r]['section_title']) for r in c['region_ids'] if r in M}
    if len(secs)>1: cross.append((c['chunk_id'],list(secs)))
rep['chunks_crossing_a_section']=cross
rep['chunks_with_more_than_one_table_or_figure']=[c['chunk_id'] for c in C if sum(1 for r in c['region_ids'] if M[r]['type']=='table')>1 or sum(1 for r in c['region_ids'] if M[r]['type']=='picture' and r not in [c['figure_id']])>(1 if c['type']=='table' else 0) or (c['type']=='text' and any(M[r]['type'] in('table','picture') for r in c['region_ids']))]
rep['text_chunks_with_table_or_picture_regions']=[c['chunk_id'] for c in C if c['type']=='text' and any(M[r]['type'] in('table','picture') for r in c['region_ids'])]
# 5 counts
bt=collections.Counter(c['type'] for c in C); rep['by_type']=dict(bt)
bs=collections.defaultdict(collections.Counter)
for c in C: bs[c['section']][c['type']]+=1
rep['by_section']={k:dict(v) for k,v in bs.items()}
def dist(xs):
    xs=sorted(xs); 
    if not xs: return {}
    q=lambda p:xs[min(len(xs)-1,int(p*len(xs)))]
    return dict(n=len(xs),min=xs[0],p10=q(.1),p25=q(.25),median=q(.5),p75=q(.75),p90=q(.9),max=xs[-1],mean=round(statistics.mean(xs),1))
rep['tokens_text']=dist([c['tokens'] for c in C if c['type']=='text']); rep['tokens_table']=dist([c['tokens'] for c in C if c['type']=='table']); rep['tokens_figure']=dist([c['tokens'] for c in C if c['type']=='figure'])
rep['embed_tokens_all']=dist([c['embed_tokens'] for c in C])
rep['text_chunks_under_40_tokens']=sum(1 for c in C if c['type']=='text' and c['tokens']<40)
ov=[c['overlap']['tokens'] for c in C if c['type']=='text' and c['overlap']]
rep['overlap']=dict(chunks_with_overlap=len(ov),text_chunks=bt['text'],tokens=dist(ov),share_of_chunk=round(statistics.mean(c['overlap']['tokens']/c['tokens'] for c in C if c['type']=='text' and c['overlap']),3) if ov else None)
rep['flags']=dict(collections.Counter(f.split(':')[0] for c in C for f in c['flags']))
rep['show_image_only_chunks']=[(c['chunk_id'],c['table_id']) for c in C if c['show_image_only']]
rep['errata_linked_chunks']=sum(1 for c in C if c['errata_ids']); rep['errata_ids_unmatched']=sorted(set(f'E{k:02d}' for k in range(1,60))&set()) 
ids=collections.Counter(e for c in C for e in c['errata_ids']); rep['errata_rows_with_chunks']=dict(ids)
rep['verified']=dict(collections.Counter((c['type'],c['verified']) .__repr__() for c in C))
rep['unique_ids']=len({c['chunk_id'] for c in C})==len(C)
rep['regions_in_several_chunks']=sum(1 for v in inchunk.values() if len(v)>1)
# rule checks on text chunks
lastsec={}
for k,ch in enumerate(C): lastsec[(ch['section'])]=ch['chunk_id']
head_end=[];leadin_end=[];cont_split=[];cut_mid=[]
for ch in C:
    if ch['type']!='text': continue
    own=[r for r in ch['regions'] if not r.get('overlap_only')]
    lines=ch['text'].split('\n')
    if own and own[-1]['type']=='section_header' and lastsec[ch['section']]!=ch['chunk_id']: head_end.append(ch['chunk_id'])
    if lines and lines[-1].rstrip().endswith(':') and lastsec[ch['section']]!=ch['chunk_id']: leadin_end.append(ch['chunk_id'])
    if ch['flags'] and 'partial_region' in ch['flags']:
        # last own line of a partial region should end a sentence
        last=lines[-1].rstrip()
        if last and not re.search(r'[.!?;:)\]"\u201d]$',last): cut_mid.append((ch['chunk_id'],last[-40:]))
firstchunk={}
for ch in C:
    for rid in ch['region_ids']:
        if not any(r['region_id']==rid and r.get('overlap_only') for r in ch['regions']): firstchunk.setdefault(rid,set()).add(ch['chunk_id'])
for i,r in live.items():
    p_=r.get('continues_from')
    if p_ in live and r['type'] in('text','list_item') and live[p_]['type'] in('text','list_item') and p_ in firstchunk and i in firstchunk and not (firstchunk[p_]&firstchunk[i]): cont_split.append((p_,i,live[i]['page']))
rep['text_chunks_ending_with_a_heading']=head_end; rep['text_chunks_ending_with_a_lead_in_colon']=leadin_end
rep['continues_from_pairs_in_different_chunks']=cont_split; rep['partial_region_chunks_not_ending_a_sentence']=cut_mid[:30]; rep['partial_region_chunks_not_ending_a_sentence_n']=len(cut_mid)

# ---- step 9 checks
import csv
ex=json.load(open('out/fix_v11_work/changes11.json'))
refids={x[2] for x in ex['refs']}
rep['reference_regions_in_chunks']=sorted(refids&set(inchunk))
# figure children: every text child of a figure is in the shown text, or (inside the image) in search_text
figmiss=[]; shown=[]
for fid,cs in fig_chunks.items():
    c=cs[0]; blob=nz(c['text']+' '+c['search_text'])
    for rid in c['region_ids']:
        r=M[rid]
        if rid==fid or r['type'] not in('text','section_header','caption','footnote','list_item','checkbox_unselected','formula','page_header'): continue
        ws=r.get('words') or []; t=nz(' '.join(w[5] for w in ws)) if ws else nz(r['text'])
        if t and t not in blob and any(x not in blob for x in t.split()): figmiss.append((r['page'],rid,t[:60]))
        if t and t in nz(c['text']): shown.append(rid)
rep['figure_child_regions_not_in_text_or_search_text']=figmiss; rep['figure_child_regions_shown']=len(shown)
# row groups: no row span crosses a part boundary; no row line repeated across parts
T={r['region_id']:r for r in M.values() if r['type']=='table'}; cross=[]; dup=[]
for tid,cs in tab_chunks.items():
    if len(cs)<2 or any(c['show_image_only'] for c in cs): continue
    cs=sorted(cs,key=lambda c:c['parts']['part']); t=T[tid]; off=t['header_rows'] if t['header_rows']>0 and not t.get('header_from') else 0
    for a,b in zip(cs,cs[1:]):
        if not a['parts']['rows'] or not b['parts']['rows']: continue
        edge=a['parts']['rows'][1]+off
        for cell in t['cells']:
            if cell['row']<=edge<cell['row']+cell['row_span']-1: cross.append((tid,cell['row'],cell['col'],cell['row_span']))
    seen=collections.Counter()
    for c in cs:
        for ln in set(l for l in c['text'].split('\n') if l.startswith('|') and not l.startswith('| ---')): seen[ln]+=1
    hdr={l for l in cs[0]['text'].split('\n')[:6]}
    dup+=[(tid,l[:60]) for l,n in seen.items() if n>1 and l not in hdr and len(l)>12 and not set(l)<=set('| -')]
rep['row_span_cells_crossing_a_part_boundary']=cross; rep['row_lines_repeated_in_several_parts_of_a_table']=dup
rep['embed_over_512']=[(c['chunk_id'],c['embed_tokens']) for c in C if c['embed_tokens']>512]
# headings directly above a table / picture that sit in another chunk
own={}
for c in C:
    for e in c['regions']:
        if not e.get('overlap_only'): own.setdefault(e['region_id'],[]).append(c['chunk_id'])
LIVE=sorted(live.values(),key=lambda r:(r['page'],r['order'])); hd=[]
for k,r in enumerate(LIVE):
    if r['type'] in('table','picture') and r['region_id'] in own and k>0:
        q=LIVE[k-1]
        if q['page']==r['page'] and q['type']=='section_header' and q.get('parent_id') is None and q.get('section_number')==r.get('section_number') and 0<=r['t']-q['b']<=60 and own.get(q['region_id'],[None])[0]!=own[r['region_id']][0]: hd.append((r['page'],r['region_id'],q['region_id'],q['text'][:50]))
rep['headings_directly_above_a_table_or_picture_in_another_chunk']=hd
rep['abbreviation_chunks_printed_pages']=[(c['chunk_id'],c['printed_pages']) for c in C if c['section'].startswith('Abbrev')]
rep['chunks_without_printed_pages']=[c['chunk_id'] for c in C if not c['printed_pages']]
ids_old={json.loads(l)['chunk_id'] for l in open('out/chunks_v4_256.jsonl')}
rows=list(csv.DictReader(open('out/id_map_v5.csv')))
rep['id_map']=dict(collections.Counter(r['change'].split(':')[0] for r in rows)); rep['old_ids_kept']=len({r['old_chunk_id'] for r in rows if r['new_chunk_id'] and r['old_chunk_id']}); rep['old_ids_total']=len(ids_old)
rep['new_ids_collide_with_old_ids_of_other_chunks']=[r for r in rows if not r['old_chunk_id'] and r['new_chunk_id'] in ids_old]
json.dump(rep,open('out/chunk_v5_work/report.json','w'),indent=1,ensure_ascii=False,default=str)
for k,v in rep.items():
    s=json.dumps(v,ensure_ascii=False,default=str); print(k,':',s[:400])
