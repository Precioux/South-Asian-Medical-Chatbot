import sys,json,collections; sys.path.insert(0,'out/test_v3/scripts')
from lib import *
fails=[];n=0;ids=collections.Counter();pages=set()
num=lambda v:isinstance(v,(int,float)) and not isinstance(v,bool)
iint=lambda v:isinstance(v,int) and not isinstance(v,bool)
opt=lambda f:(lambda v:v is None or f(v))
REQ=dict(page=iint,l=num,t=num,r=num,b=num,region_id=iint,order=num,type=lambda v:isinstance(v,str) and v,text=lambda v:isinstance(v,str),
  excluded=lambda v:isinstance(v,bool),printed_page=opt(iint),page_scanned=lambda v:isinstance(v,bool),page_language=lambda v:isinstance(v,list) and v and all(isinstance(x,str) for x in v))
PRESENT=['parent_id','caption_of','continues_from','docling_ref','chapter','section_number','section_title','printed_page']
absent=collections.defaultdict(list)
for ln,line in enumerate(open('out/map_filled_v4.jsonl',encoding='utf-8'),1):
    n+=1
    try: r=json.loads(line)
    except Exception as e: fails.append((ln,'','','invalid JSON '+str(e))); continue
    p=r.get('page'); i=r.get('region_id'); ids[i]+=1; pages.add(p)
    bad=lambda m:fails.append((ln,p,i,m))
    for k,f in REQ.items():
        if k not in r: bad('missing '+k)
        elif not f(r[k]):
            if k=='text' and r[k] is None and p in(4,5,6,7,8): continue   # scanned pages: expected
            bad(f'bad type {k}={r[k]!r}')
    for k in PRESENT:
        if k not in r: absent[k].append((p,i,r['type']))
    for k in ('parent_id','caption_of','continues_from','section_number'):
        if r.get(k) is not None and not iint(r[k]): bad(f'bad type {k}')
    if r.get('excluded') and not r.get('exclude_reason'): bad('excluded without reason')
    if not r.get('excluded') and r.get('section_title') is None: bad('non-excluded without section_title')
    if not r.get('excluded') and r.get('chapter') is not None and r.get('section_number') is None and p not in(16,284): bad('chapter without section_number')
    if all(num(r.get(k)) for k in 'ltrb') and not(r['l']<=r['r'] and r['t']<=r['b']): bad('inverted box')
    if TEXTLIKE(r):
        if not isinstance(r.get('words'),list): bad('text region without words list')
        else:
            for w in r['words']:
                if not(len(w)==6 and iint(w[0]) and all(num(x) for x in w[1:5]) and isinstance(w[5],str) and w[0]==p): bad(f'bad word record {w}'); break
        if r.get('in_table') is not None and r.get('words'): bad('in_table but words non-empty')
    if r['type']=='table':
        for k in ('cells','n_rows','n_cols','header_rows','header_from','continues_to','grid_box','grid_source','verified','image_table'):
            if k not in r: bad('table missing '+k)
        for c in r.get('cells',[]):
            if not all(k in c for k in ('row','col','row_span','col_span','box','text','verified','words')): bad('cell missing field'); break
    if r['type']=='picture':
        for k in ('figure_class','image_png','image_webp','caption_text','caption_source','caption_region_ids','title_is_real','figure_number','text_inside','ocr_text','ocr_verified','referenced_by'):
            if k not in r: bad('picture missing '+k)
dup=[i for i,c in ids.items() if c>1]
for i in dup: fails.append(('','',i,'duplicate region_id'))
miss=sorted(set(range(1,475))-pages)
for p in miss: fails.append(('',p,'','page absent'))
# order: unique per page; new table regions order = parent order + 0.5
for p,rs in PAGE.items():
    c=collections.Counter(r['order'] for r in rs)
    for o,k in c.items():
        if k>1: fails.append(('',p,'',f'order {o} used {k} times'))
    for r in rs:
        if r['order']!=int(r['order']):
            par=ID.get(r.get('parent_id'))
            if r.get('split_from') is not None and 0<r['order']-ID[r['split_from']]['order']<0.1: continue   # test_v3: split tables follow their parent
            if not par or r['order']!=par['order']+0.5 or r['type']!='table': fails.append(('',p,r['region_id'],'fractional order not parent+0.5'))
    ints=sorted(r['order'] for r in rs if r['order']==int(r['order']))
    if ints!=list(range(len(ints))): fails.append(('',p,'',f'integer orders not consecutive {ints[:10]}'))
write_csv('t01_failures.csv',['line','page','region_id','problem'],fails)
print('lines',n,'unique ids',len(ids),'pages',len(pages),'fails',len(fails))
print(collections.Counter(f[3][:50] for f in fails).most_common(20))
print({k:(len(v),collections.Counter(x[2] for x in v).most_common(5)) for k,v in absent.items()})
print(fails[:20])
# absent optional-link keys vs source
S={r['region_id']:r for r in map(json.loads,open('out/page_text_v9.jsonl'))}
diff=[]
for i,s in S.items():
    for k,v in s.items():
        if i not in ID: diff.append((i,'region lost'));break
        if ID[i].get(k)!=v: diff.append((i,k,s['page'],str(v)[:40],str(ID[i].get(k))[:40]))
print('input fields changed',collections.Counter(d[1] for d in diff)); print([d for d in diff][:12])
write_csv('t01_input_fields_changed.csv',['region_id','field','page','before','after'],diff)
print('new ids',sorted(set(ID)-set(S)))

print('--- scanned pages 4-8')
for p in range(4,9):
    rs=PAGE[p]
    print(p,'regions',len(rs),'page_scanned',all(r['page_scanned'] for r in rs),'words',sum(len(r.get('words') or []) for r in rs),'language',rs[0]['page_language'] if rs else None,'types',dict(collections.Counter(r['type'] for r in rs)),'excluded',dict(collections.Counter(r.get('exclude_reason') for r in rs)))
