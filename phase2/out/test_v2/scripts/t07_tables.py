from lib import *
T7=[r for r in R if r['type']=='table']
fa=collections.defaultdict(list)
nw=0
for t in T7:
    p=t['page']
    gb=t['grid_box']
    for q in poppler()[p]:
        cx,cy=(q[0]+q[2])/2,(q[1]+q[3])/2
        inn=lambda b:b[0]<=cx<=b[2] and b[1]<=cy<=b[3]
        if not(inn(box(t)) or inn(gb)): continue
        nw+=1
        hits=[]
        # test_v2: a split frame keeps l/t/r/b, so its words may sit in a sibling part
        fam=t.get('split_from') or t['region_id']
        sib=[((x['region_id'],k),c) for x in T7 if x['page']==p and x['region_id']!=t['region_id'] and (x.get('split_from') or x['region_id'])==fam for k,c in enumerate(x['cells'])]
        for k,c in list(enumerate(t['cells']))+sib:
            for w in c['words']:
                if min(w[3],q[2])-max(w[1],q[0])>0.4 and w[2]-1<=cy<=w[4]+1: hits.append(k)
        if not hits: fa['word in table box in no cell'].append((p,t['region_id'],q[4]))
        elif len(set(hits))>1: fa['engine word spread over cells'].append((p,t['region_id'],q[4],sorted(set(map(str,hits)))))
    # grid
    occ=collections.Counter()
    for c in t['cells']:
        if c['row_span']<1 or c['col_span']<1: fa['bad span'].append((p,t['region_id']))
        for i in range(c['row'],c['row']+c['row_span']):
            for j in range(c['col'],c['col']+c['col_span']): occ[(i,j)]+=1
    full={(i,j) for i in range(t['n_rows']) for j in range(t['n_cols'])}
    gaps=full-set(occ); over=[k for k,v in occ.items() if v>1]; outg=set(occ)-full
    if gaps: fa['grid gaps'].append((p,t['region_id'],len(gaps)))
    if over: fa['grid overlaps'].append((p,t['region_id'],len(over)))
    if outg: fa['span outside grid'].append((p,t['region_id'],len(outg)))
    per=collections.Counter(i for i,j in occ for _ in range(occ[(i,j)]))
    if any(per[i]!=t['n_cols'] for i in range(t['n_rows'])): fa['unequal columns per row'].append((p,t['region_id'],t['n_cols'],dict(per)))
    h=t.get('header_from')
    if h:
        s=ID.get(h['region_id'])
        if not s or s['type']!='table': fa['header_from not a table'].append((p,t['region_id'],h))
        elif not(1<=h['header_rows']<=s['n_rows']) or s['header_rows']<h['header_rows']: fa['header_from no real header row'].append((p,t['region_id'],h,s['page'],s['header_rows']))
    hr=t.get('header_row_index')
    if t['header_rows']>t['n_rows']: fa['header_rows > n_rows'].append((p,t['region_id']))
    if t.get('continues_from') is not None:
        first=t
        while first.get('continues_from') is not None: first=ID[first['continues_from']]
        if first['n_cols']!=t['n_cols']: fa['continued: column count differs from first part'].append((p,t['region_id'],t['n_cols'],first['page'],first['region_id'],first['n_cols']))
        if h is None: fa['(info) continued table without header_from'].append((p,t['region_id'],first['region_id'],first['header_rows']))
    if t['image_table'] and (any(c['verified'] is not False for c in t['cells'])): fa['image table cell not verified false'].append((p,t['region_id'],collections.Counter(str(c['verified']) for c in t['cells'])))
    # image table = no text layer inside: independent check
    n=sum(1 for q in poppler()[p] if box(t)[0]<=(q[0]+q[2])/2<=box(t)[2] and box(t)[1]<=(q[1]+q[3])/2<=box(t)[3])
    if n==0 and not t['image_table']: fa['no text layer but image_table false'].append((p,t['region_id']))
    if t['image_table'] and n>20: fa['(info) image_table with text-layer words'].append((p,t['region_id'],n))
    empty=sum(not c['text'].strip() for c in t['cells'])
    if empty==len(t['cells']): fa['all cells empty'].append((p,t['region_id']))
print('tables',len(T7),'engine words in boxes',nw,'cells',sum(len(t['cells']) for t in T7))
print('verified',collections.Counter(str(t['verified']) for t in T7),'grid_source',collections.Counter(t['grid_source'] for t in T7),'image',sum(t['image_table'] for t in T7))
print('cell verified by image_table',collections.Counter((t['image_table'],str(c['verified'])) for t in T7 for c in t['cells']))
for k,v in fa.items(): print(k,len(v),v[:40])
# header_from header rows really look like header (text)
for t in T7:
    if t.get('header_from'):
        s=ID[t['header_from']['region_id']]; n=t['header_from']['header_rows']
        print('HDR',t['page'],t['region_id'],'<-',s['page'],s['region_id'],n,[c['text'][:25] for c in s['cells'] if c['row']<n])
# 25 reference tables
V2={x['region_id']:x for x in map(json.loads,open('out/tables_v4.jsonl'))}
ref=json.load(open('out/tables_3a/reference_tables.json'))
refset=json.load(open('out/tables_3a/reference_set.json'))
print('ref keys',type(ref),list(ref)[:5] if isinstance(ref,dict) else len(ref),'| set',type(refset),list(refset)[:6])
json.dump(dict(fa),open(f'{T}/t07_tables.json','w'),ensure_ascii=False,indent=1)
ch=[]
for i,v in V2.items():
    m=ID[i]
    a=[(c['row'],c['col'],c['row_span'],c['col_span'],c['text'],c['box'],c['verified']) for c in v['cells']]
    b=[(c['row'],c['col'],c['row_span'],c['col_span'],c['text'],c['box'],c['verified']) for c in m['cells']]
    d=[k for k in ('n_rows','n_cols','header_rows','header_from','continues_to','continues_from','grid_source','verified','image_table') if v.get(k)!=m.get(k)]
    if a!=b or d or v['box']!=m['grid_box']: ch.append((i,v['grid_source'],a!=b,d))
print('tables_v4 vs map: checked',len(V2),'differ',len(ch),ch[:10])
