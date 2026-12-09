"""Step 5: map_filled_v1.jsonl = page_text_v6 + tables_v2 + figures_v1 (run from phase2/, senv)."""
import sys,json,re,csv,collections,os
sys.path.insert(0,'out/tables_3a')
from common import page_words
W='out/map_filled_work'
OUT=sys.argv[1] if len(sys.argv)>1 else 'out'   # reproducibility runs write elsewhere
if OUT!='out': W=OUT
R=[json.loads(l) for l in open('out/page_text_v6.jsonl')]
SRC={r['region_id']:r for r in R}
T={t['region_id']:t for t in map(json.loads,open('out/tables_v2.jsonl'))}
F={o['region_id']:o for o in map(json.loads,open('out/figures_v1.jsonl'))}
M={r['region_id']:dict(r) for r in R}
TEXTLIKE=lambda r:r['type'] not in('table','picture','page_background')
NEW=[i for i in T if i not in M]
for i in NEW:
    t=T[i]; par=M[t['parent_id']]
    M[i]=dict(region_id=i,page=t['page'],order=par['order']+0.5,type='table',l=t['l'],t=t['t'],r=t['r'],b=t['b'],text='',
              source=t['source'],docling_ref=t['docling_ref'],parent_id=t['parent_id'],caption_of=t['caption_of'],continues_from=t['continues_from'])
PAGE=collections.defaultdict(list)
for r in M.values(): PAGE[r['page']].append(r)
for p in PAGE: PAGE[p].sort(key=lambda r:r['order'])
cx=lambda b:(b[0]+b[2])/2; cy=lambda b:(b[1]+b[3])/2
def holds(box,w,pad=0): return box[0]-pad<=cx(w)<box[2]+pad and box[1]-pad<=cy(w)<box[3]+pad
area=lambda b:(b[2]-b[0])*(b[3]-b[1])
rbox=lambda r:(r['l'],r['t'],r['r'],r['b'])
squash=lambda s:re.sub(r'[\s^_]','',s or '')

# ---- tables
CAPFOR=collections.defaultdict(list)   # caption region -> targets (corrected)
for i,t in T.items():
    m=M[i]
    for k in ('n_rows','n_cols','header_rows','header_row_index','header_from','continues_to','grid_source','verified','image_table','notes','checks_failed'): m[k]=t[k]
    m['grid_box']=t['box']
    m['cells']=[dict(row=c['row'],col=c['col'],row_span=c['row_span'],col_span=c['col_span'],box=c['box'],text=c['text'],verified=c['verified'],words=[]) for c in t['cells']]
    assert m.get('continues_from') in (None,t['continues_from'])
    m['continues_from']=t['continues_from']
    caps=sorted(set(t['captions'])|set(t['captions_added']))
    m['caption_region_ids']=caps; m['caption_text']='; '.join(M[c]['text'] for c in caps) or None
    for c in caps: CAPFOR[c].append(i)

# ---- words: exactly one place each
def read_order(ws):
    lines=[]
    for w in sorted(ws,key=cy):
        if lines and cy(w)<lines[-1][0]+0.5*(w[3]-w[1]): lines[-1][1].append(w)
        else: lines.append([cy(w),[w]])
    return [w for _,l in lines for w in sorted(l,key=lambda w:w[0])]
def text_order(ws,text):
    """order words as the region text reads them: walk the text, take the longest unused word that starts here."""
    s=squash(text); left=[(squash(w[4]),w) for w in read_order(ws)]; out=[]; pos=0
    ends={0}
    for tok in (text or '').split(): ends.add(max(ends)+len(squash(tok)))   # token boundaries in s
    while pos<len(s) and left:
        c=[(len(q),-k) for k,(q,_) in enumerate(left) if q and s.startswith(q,pos)]
        if not c: pos+=1; continue
        n,k=max(c,key=lambda x:(pos+x[0] in ends,x[0],x[1])); out.append(left.pop(-k)[1]); pos+=n
    return out+[w for _,w in left]
rec=lambda p,w:[p,round(w[0],2),round(w[1],2),round(w[2],2),round(w[3],2),w[4]]
got=collections.defaultdict(list); lost=[]; total=0; from_region=collections.defaultdict(collections.Counter)
orig_regs={p:[r for r in PAGE[p] if r['region_id'] in SRC and r['type']!='page_background'] for p in PAGE}
scanned={4,5,6,7,8,165}
for p in range(1,475):
    ws=page_words(p); total+=len(ws)
    tabs=[M[i] for i in T if M[i]['page']==p]
    for w in ws:
        home=[r for r in orig_regs.get(p,[]) if holds(rbox(r),w)]
        home=min(home,key=lambda r:area(rbox(r))) if home else None   # the step 4 rule
        cells=[(area(c['box']),t['region_id'],k) for t in tabs for k,c in enumerate(t['cells']) if c['box'] and holds(c['box'],w)]
        if cells:
            _,tid,k=min(cells); got[('cell',tid,k)].append(w)
            if home is not None and TEXTLIKE(home): from_region[home['region_id']][tid]+=1
        elif home is None: lost.append((p,w[4],'no region'))
        else: got[('reg',home['region_id'])].append(w)
outside_cells=[]
for key,ws in got.items():
    if key[0]=='cell':
        _,tid,k=key; M[tid]['cells'][k]['words']=[rec(M[tid]['page'],w) for w in read_order(ws)]
    else:
        r=M[key[1]]
        if r['type']=='table':
            r['words_outside_cells']=[rec(r['page'],w) for w in read_order(ws)]
            outside_cells.append((r['page'],r['region_id'],len(ws),' '.join(w[4] for w in read_order(ws))[:120]))
        else: r['words']=[rec(r['page'],w) for w in text_order(ws,r.get('text') or r.get('picture_text'))]
for r in M.values():
    if TEXTLIKE(r): r.setdefault('words',[])
# in_table
partial=[]; 
for p,regs in PAGE.items():
    for r in regs:
        if not TEXTLIKE(r): continue
        c=((r['l']+r['r'])/2,(r['t']+r['b'])/2); box=(c[0],c[1],c[0],c[1])
        inbox=[t for t in regs if t['region_id'] in T and holds(t['grid_box'],box)]
        moved=from_region.get(r['region_id'])
        tid=min(inbox,key=lambda t:area(t['grid_box']))['region_id'] if inbox else (moved.most_common(1)[0][0] if moved else None)
        if tid is None: continue
        if not r['words'] and (moved or inbox): r['in_table']=tid
        else:
            if moved or inbox: partial.append((r['page'],r['region_id'],tid,len(r['words']),sum(moved.values()) if moved else 0,(r['text'] or '')[:60]))
            if moved: r['words_partly_in_table']=moved.most_common(1)[0][0]

# ---- figures
for i,o in F.items():
    m=M[i]
    for k in ('figure_class','image_png','image_webp','caption_text','caption_source','caption_region_ids','figure_label','figure_number','text_inside','ocr_text','referenced_by','nested_in','section_title'):
        if k!='section_title': m[k]=o.get(k)
    m['ocr_verified']=False if o.get('ocr_text') else None
    m['ocr_use']='search_only' if o.get('ocr_text') else None
    m['title_is_real']=o['caption_source'] in ('text_layer','in_image') if o['caption_text'] else False
    if o['caption_source'] in('text_layer','heading'):
        for c in o['caption_region_ids']: CAPFOR[c].append(i)
M[7132]['pdf_damaged']=True
# the same table is printed twice (p414 and p424): the second copy points to the first
assert [(c['row'],c['col'],c['text']) for c in T[9383]['cells']]==[(c['row'],c['col'],c['text']) for c in T[9384]['cells']]
M[9384]['duplicate_of']=9383; M[T[9384]['parent_id']]['duplicate_of']=T[9383]['parent_id']
for r in M.values():
    i=r['region_id']
    if i in CAPFOR: r['used_as_caption']=True; r['caption_for']=sorted(set(CAPFOR[i]))
    if r.get('caption_of') is not None and r['caption_of'] not in CAPFOR.get(i,[]): r['caption_of_superseded']=True

# ---- sections
SEC=json.load(open('../out/pipeline/stage4_chunk/sections.json'))['sections']
assert len(SEC)==51
norm=lambda s:re.sub(r'[^a-z0-9]','',s.lower())
starts=[]
for s in SEC:
    assert s['start_page']==s['printed_page']+13,s
    h=[r for r in PAGE[s['start_page']] if norm(s['heading_line']) in norm(r.get('text') or '')]
    assert h,s
    h=min(h,key=lambda r:r['order']); starts.append(((s['start_page'],h['order']),s,h['region_id']))
FRONT=[(1,3,'Cover'),(4,5,'Decision Letter'),(6,8,'Preface'),(9,10,'Contents'),(11,13,'Abbreviation'),(14,15,'Introduction')]
for r in M.values():
    p=r['page']; cur=None
    for k,s,_ in starts:
        if k<=(p,r['order']): cur=s
    ch,num,title=(cur['chapter'],cur['number'],cur['title']) if cur else (None,None,None)
    front=next((n for a,b,n in FRONT if a<=p<=b),None)
    if front: ch,num,title=None,None,front
    if p==16: ch,num,title='I',None,None
    if p==284: ch,num,title='II',None,None
    r['chapter']=ch; r['section_number']=num; r['section_title']=title
    r['printed_page']=p-13 if p>=14 else None
    r['page_scanned']=p in scanned
    r['page_language']=['km'] if p in(4,5,6) else (['km','en'] if p in(1,266) else ['en'])

# ---- excluded
ordered=sorted(M.values(),key=lambda r:(r['page'],r['order']))
is_float=lambda r:r['type']=='table' or (r['type'] in('picture','page_background') and r.get('figure_class') not in('other',None))
zone={}; protected=[]
for r in ordered:
    p=r['page']
    if p<=8: zone[r['region_id']]='cover and front pages'
    elif p<=10: zone[r['region_id']]='table of contents'
    elif p in(16,284): zone[r['region_id']]='chapter contents page'
CIT=re.compile(r'(^\W*\[?\d{1,3}[\]\.\)\-:]|^\d{1,3}\s|doi|https?:|www\.|\.pdf|%\d|_match|\b(19|20)\d\d\b|et al)',re.I)
STOP=re.compile(r'^\W*(annex|abbreviation|appendix)',re.I)
heads=[r for r in ordered if r['type']=='section_header' and re.search(r'refer[ea]nces?',r['text'] or '',re.I)]
stops=[]; ref_blocks=[]
for h in heads:
    n=0; i=ordered.index(h); stopped=False; zone[h['region_id']]='reference list'
    for r in ordered[i+1:]:
        if r['section_number']!=h['section_number'] or r['chapter']!=h['chapter'] or r['page'] in(284,): break
        if r['type']=='page_footer': continue
        if stopped:
            if is_float(r): protected.append((r['page'],r['region_id'],r['type'],'after a REFERENCES heading; not excluded'))
            continue
        t=(r.get('text') or '').strip()
        if is_float(r) or STOP.match(t) or not (CIT.search(t) or r['type']=='list_item'):
            stopped=True; stops.append((r['page'],r['region_id'],r['type'],t[:60]))
            if is_float(r): protected.append((r['page'],r['region_id'],r['type'],'after a REFERENCES heading; not excluded'))
            continue
        zone[r['region_id']]='reference list'; n+=1
    ref_blocks.append((h['page'],n))
for r in ordered:
    if r['type'] in('page_footer','page_header') and not r.get('used_as_caption'): zone[r['region_id']]='page header or footer'
for i,why in list(zone.items()):
    if is_float(M[i]): protected.append((M[i]['page'],i,M[i]['type'],f'inside "{why}"; not excluded')); del zone[i]
for r in M.values():
    r['excluded']=r['region_id'] in zone
    if r['excluded']: r['exclude_reason']=zone[r['region_id']]
with open(f'{OUT}/excluded.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['page','region_id','type','reason','text'])
    for r in ordered:
        if r['excluded']: w.writerow([r['page'],r['region_id'],r['type'],r['exclude_reason'],(r.get('text') or '')[:150]])
with open(f'{OUT}/excluded_protected.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['page','region_id','type','why_it_would_have_been_excluded']); w.writerows(protected)

# ---- errata
E='out/guideline_errata.csv'; rows=list(csv.reader(open(E,newline='')))
if OUT=='out' and not any(x[0]=='355' for x in rows):
    with open(E,'a',newline='') as f:
        csv.writer(f,lineterminator='\n' if b'\r\n' not in open(E,'rb').read() else '\r\n').writerow(['355','figure 7132 "Management of HFrEF" (page damaged in the PDF itself)',
          'Di; Anticoa lat; Heart transplantati on; Ferric ca altose; "/ 50 ms" with no >= sign before 150 ms',
          'damaged labels; confirmed with two renderers (Poppler, user; PyMuPDF)','yes'])

out=sorted(M.values(),key=lambda r:(r['page'],r['order']))
open(f'{OUT}/map_filled_v1.jsonl','w').write(''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in out))

# ---- checks
chk={}
assert set(M)==set(SRC)|set(NEW) and len(NEW)==8
ADDR=['page','l','t','r','b','region_id','docling_ref','parent_id','caption_of','order','type','text']
changed=collections.Counter()
for i,s in SRC.items():
    for k,v in s.items():
        if M[i].get(k)!=v: changed[k]+=1
    for k in ADDR: assert M[i].get(k)==s.get(k),(i,k)
    if s['type']!='table': assert M[i].get('continues_from')==s.get('continues_from')
chk['input_fields_changed']=dict(changed)
bad=[]
for r in M.values():
    refs=[r.get(k) for k in('parent_id','caption_of','continues_from','continues_to','in_table','nested_in','words_partly_in_table','duplicate_of')]
    if r.get('header_from'): refs.append(r['header_from']['region_id'])
    refs+=r.get('caption_region_ids') or []; refs+=r.get('caption_for') or []
    refs+=[x['region_id'] for x in r.get('referenced_by') or []]; refs+=[t for x in r.get('refs') or [] for t in x['targets']]
    bad+=[(r['region_id'],x) for x in refs if x is not None and x not in M]
chk['bad_links']=bad
placed=collections.Counter()
for r in M.values():
    for w in (r.get('words') or [])+(r.get('words_outside_cells') or []): placed[tuple(w)]+=1
    for c in r.get('cells') or []:
        for w in c['words']: placed[tuple(w)]+=1
    if r.get('in_table') is not None: assert not r['words']
want=collections.Counter(tuple(rec(p,w)) for p in range(1,475) for w in page_words(p))
chk.update(words_total=total,words_missing=sum((want-placed).values()),words_extra=sum((placed-want).values()),lost=lost[:10])
cnt=collections.Counter()
for r in M.values():
    if r.get('cells') is not None:
        cnt['in_cells']+=sum(len(c['words']) for c in r['cells']); cnt['table_outside_cells']+=len(r.get('words_outside_cells') or [])
    elif TEXTLIKE(r): cnt['in_text_regions']+=len(r['words'])
    else: cnt['in_figures']+=len(r.get('words') or [])
chk['word_places']=dict(cnt)
chk['no_section']=[(r['page'],r['region_id'],r['type']) for r in M.values() if not r['excluded'] and r['section_title'] is None]
textdiff=[(r['page'],r['region_id'],r['text'][:60],' '.join(w[5] for w in r['words'])[:60]) for r in M.values() if TEXTLIKE(r) and r.get('in_table') is None and not r.get('words_partly_in_table') and squash(r['text'])!=squash(''.join(w[5] for w in r['words']))]
celldiff=[(m['page'],i,c['row'],c['col'],c['text'][:60],' '.join(w[5] for w in c['words'])[:60],c['verified']) for i,m in M.items() if i in T for c in m['cells'] if c['box'] and c['words'] and squash(c['text'])!=squash(''.join(w[5] for w in c['words']))]
cellempty=[(m['page'],i,c['row'],c['col'],c['text'][:50]) for i,m in M.items() if i in T and not m['image_table'] for c in m['cells'] if c['text'].strip() and not c['words']]
chk.update(regions_before=len(SRC),regions_after=len(M),new_regions=NEW,
  in_table=sum(r.get('in_table') is not None for r in M.values()),partial=len(partial),
  text_vs_words_differ=len(textdiff),cells_text_differs=len(celldiff),cells_text_without_words=len(cellempty),
  tables_outside_cells=len(outside_cells),
  used_as_caption=sum(bool(r.get('used_as_caption')) for r in M.values()),caption_of_superseded=sum(bool(r.get('caption_of_superseded')) for r in M.values()),
  title_is_real=sum(bool(r.get('title_is_real')) for r in M.values()),
  excluded=dict(collections.Counter(zone.values())),protected=len(protected),ref_headings=len(heads),
  size_before=os.path.getsize('out/page_text_v6.jsonl'),size_after=os.path.getsize(f'{OUT}/map_filled_v1.jsonl'))
print(json.dumps(chk,ensure_ascii=False))
json.dump(dict(chk,partial_list=partial,textdiff=textdiff,celldiff=celldiff,cellempty=cellempty,outside_cells=outside_cells,ref_stops=stops,ref_blocks=ref_blocks,protected_list=protected,section_starts=[(s['number'],s['start_page'],h) for _,s,h in starts]),open(f'{W}/report.json','w'),ensure_ascii=False,indent=1)
for n,L in (('PARTIAL',partial),('TEXTDIFF',textdiff),('CELLDIFF',celldiff),('CELLEMPTY',cellempty),('OUTSIDE',outside_cells),('STOPS',stops),('PROTECTED',protected)):
    print(n,len(L)); [print('  ',x) for x in L[:15]]
