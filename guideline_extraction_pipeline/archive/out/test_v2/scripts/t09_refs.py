from lib import *
RX=re.compile(r'\b(Figures?|Figs?|Algorithms?|Tables?|Graphics?)(?![A-Za-z])[\s\._\-#:]*(?:n[°o]\.?\s*)?(\d{1,2})(?!\d)',re.I)
kind=lambda s:'table' if s.lower().startswith('table') else ('algorithm' if s.lower().startswith('algo') else ('graphic' if s.lower().startswith('graph') else 'figure'))
sec=lambda r:(r['chapter'],r['section_number'],r['section_title'])
# targets: floats (their own caption) and caption-like lines
targets=collections.defaultdict(set); printed=collections.defaultdict(set)
for r in R:
    if r['type'] in('table','picture','page_background') and r.get('caption_text'):
        m=RX.match(r['caption_text'].strip())
        if m: targets[(sec(r),kind(m.group(1)),int(m.group(2)))].add(r['region_id'])
    if r['type'] in('table','picture') and r.get('figure_number') is not None and r.get('figure_label'):
        targets[(sec(r),kind(r['figure_label']),int(r['figure_number']))].add(r['region_id'])
    if TEXTLIKE(r) and not r.get('excluded'):
        m=RX.match((r.get('text') or '').strip())
        if m: printed[(sec(r),kind(m.group(1)),int(m.group(2)))].add(r['region_id'])
mentions=[]
for r in R:
    if r.get('excluded'): continue
    strs=[]
    if TEXTLIKE(r): strs.append(r.get('text') or '')
    strs+= [c['text'] for c in r.get('cells') or []]
    for s in strs:
        for m in RX.finditer(s):
            is_caption = m.start()<3 and (r.get('used_as_caption') or r['type']=='caption')
            mentions.append((r,m.group(0),kind(m.group(1)),int(m.group(2)),is_caption,s))
res=[];c=collections.Counter()
for r,txt,k,n,iscap,s in mentions:
    if iscap: c['caption itself']+=1; continue
    fam={'table':['table'],'figure':['figure','graphic','algorithm'],'algorithm':['algorithm','figure','graphic'],'graphic':['graphic','figure','algorithm']}[k]
    t=targets.get((sec(r),k,n),set())
    status='resolved (same label)' if t else None
    if not t:
        alt=set().union(*[targets.get((sec(r),f,n),set()) for f in fam])
        if alt: status='resolved only under another label'; t=alt
    if not t:
        p=printed.get((sec(r),k,n),set())-{r['region_id']}
        if p: status='caption text printed in section but not linked to a float'; t=p
    if not t:
        other=[key for key in targets if key[1]==k and key[2]==n and key[0]!=sec(r)]
        status='unresolved'
    refs=[x for x in r.get('refs') or [] if x['label']==k and x['number']==n]
    res.append((r['page'],r['region_id'],txt,k,n,status,sorted(t),r.get('section_number'),refs[0]['status'] if refs else 'no refs entry',refs[0]['targets'] if refs else '',s[:150]))
    c[status]+=1
write_csv('t09_mentions.csv',['page','region_id','mention','label','number','tester_status','tester_targets','section','map_refs_status','map_refs_targets','text'],res)
print('mentions',len(mentions),dict(c))
for x in res:
    if x[5]!='resolved (same label)': print(x[0],x[1],x[2],'|',x[5],x[6],'| map:',x[8],x[9],'|',x[10][:80])
print('--- map says resolved: check targets')
for x in res:
    if x[8]=='resolved' and x[9]:
        bad=[t for t in x[9] if sec(ID[t])!=sec(ID[x[1]])]
        if bad or (x[6] and x[5].startswith('resolved') and not set(x[9])&set(x[6])): print('  disagree',x[0],x[1],x[2],'map',x[9],'tester',x[6],'bad-section',bad)
print('map refs status',collections.Counter(y['status'] for r in R for y in r.get('refs') or []))
# referenced_by consistency
fw={(r['region_id'],t) for r in R for y in r.get('refs') or [] for t in y['targets']}
bw={(x['region_id'],r['region_id']) for r in R for x in r.get('referenced_by') or []}
print('refs/referenced_by one-way',len(fw-bw),len(bw-fw),list(fw-bw)[:5],list(bw-fw)[:5])
# all links
bad=[];n=0;cnt=collections.Counter()
for r in R:
    L=[(k,r.get(k)) for k in('parent_id','caption_of','continues_from','continues_to','in_table','duplicate_of','nested_in','words_partly_in_table')]
    if r.get('header_from'): L.append(('header_from',r['header_from']['region_id']))
    L+=[('caption_region_ids',x) for x in r.get('caption_region_ids') or []]+[('caption_for',x) for x in r.get('caption_for') or []]
    L+=[('referenced_by',x['region_id']) for x in r.get('referenced_by') or []]+[('refs',t) for y in r.get('refs') or [] for t in y['targets']]
    for k,v in L:
        if v is None: continue
        n+=1; cnt[k]+=1
        if v not in ID: bad.append((r['page'],r['region_id'],k,v))
        elif k=='in_table' and ID[v]['type']!='table': bad.append((r['page'],r['region_id'],k,v,'not a table'))
        elif v==r['region_id']: bad.append((r['page'],r['region_id'],k,v,'self'))
print('links checked',n,dict(cnt),'bad',bad[:20],len(bad))
# caption_of vs caption_for consistency
inc=[(r['page'],r['region_id'],r['caption_of'],r.get('caption_for')) for r in R if r.get('caption_of') is not None and not r.get('caption_of_superseded') and r['caption_of'] not in (r.get('caption_for') or [])]
print('caption_of not in caption_for and not superseded',inc[:10],len(inc))
mult=[(r['page'],r['region_id'],r['caption_for'],(r.get('text') or '')[:60]) for r in R if len(r.get('caption_for') or [])>1]
print('captions used for >1 float',len(mult),mult[:20])
back=[(r['page'],r['region_id'],c) for r in R for c in r.get('caption_region_ids') or [] if r['region_id'] not in (ID[c].get('caption_for') or [])]
print('caption_region_ids without back caption_for',back[:20],len(back))
