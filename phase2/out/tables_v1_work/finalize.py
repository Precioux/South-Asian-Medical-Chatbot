"""Step 3b parts C-E: assemble out/tables_v1.jsonl, compare with the 25 references, link continuations and captions, check."""
import sys,json,collections,re,os,copy
sys.path.insert(0,'out/tables_3b')
from lib import *
W='out/tables_v1_work'; R=regions()
text=json.load(open(W+'/text.json')); auto=json.load(open('out/tables_3b/auto.json'))
refs={t['rid']:t for t in json.load(open('out/tables_3a/reference_tables.json'))['tables']}
refwords=lambda rid:{w['id']:w for w in json.load(open(f'out/tables_3a/words/{rid}.json'))}
ADDR=['page','l','t','r','b','region_id','docling_ref','parent_id','caption_of','continues_from']
KHMER=re.compile('[ក-៿]')
def record(t,image):
    if t['region_id'] in R: rec=dict(R[t['region_id']])           # all v5 fields of the region
    else: rec={k:t.get(k) for k in ADDR}; rec.update(type='table',source=t['source'])
    for k in ADDR: rec.setdefault(k,None)
    rec.update(box=t['box'],image_table=image,continues_to=None,header_from=None,notes=[],outside_words=[],captions=[],captions_added=[])
    return rec
tables=[]
for t in text:
    rec=record(t,False)
    rec.update(grid_source='pymupdf_lines' if t['source']=='table_in_picture' else 'docling',verified='auto',header_rows=t['header_rows'],words=t['words'])
    cells=[]
    for c in t['cells']:
        v='auto'
        if t['page']==266 and KHMER.search(c['text']): v=False
        cells.append(dict(row=c['r'],col=c['c'],row_span=c['rs'],col_span=c['cs'],box=c['box'],text=c['text'],verified=v,word_ids=c['word_ids']))
    rec['cells']=cells; rec['notes']=list(t['auto_notes'])
    if any(c['verified'] is False for c in cells): rec['notes'].append('Khmer cells: the text layer differs from print (broken encoding); verified false')
    tables.append(rec)
for t in auto:
    if not t['image_table']: continue
    j=json.load(open(f"{W}/img/{t['region_id']}.json")); rec=record(t,True)
    rec.update(grid_source='image_table',verified=False,header_rows=j['header_rows'],words=[],is_table=j['is_table'],continuation_seen=j.get('continuation',False))
    rec['cells']=[dict(row=c['r'],col=c['c'],row_span=c.get('rs',1),col_span=c.get('cs',1),box=None,text=norm(c['text']),verified=False) for c in j['cells']]
    rec['notes']=['read from the page image by Claude Code (MinerU draft); '+('checked by a second sub-agent' if os.path.exists(f"{W}/imgcheck/{t['region_id']}.json") else 'NOT independently checked')+'; show the image']+([j['notes']] if j.get('notes') else [])
    tables.append(rec)
def shp(rec):
    return shape([dict(r=c['row'],c=c['col'],rs=c['row_span'],cs=c['col_span']) for c in rec['cells']])
# ---- compare with the reference, then replace
by_parent={t['parent_id']:t for t in tables if t['source']=='table_in_picture'}
byid={t['region_id']:t for t in tables}
cmp=[]; nid=max(max(R),max(byid))+1
for rid,ref in refs.items():
    rec=byid.get(rid) or by_parent.get(rid)
    if rec is None:
        p=R[rid]; rec=dict(page=p['page'],l=p['l'],t=p['t'],r=p['r'],b=p['b'],region_id=nid,docling_ref=None,parent_id=rid,caption_of=None,continues_from=None,type='table',source='reference_image_table',
            box=[p['l'],p['t'],p['r'],p['b']],image_table=True,continues_to=None,header_from=None,notes=['picture region holding an image table; not found by the automatic build'],outside_words=[],captions=[],captions_added=[],cells=[],words=[],header_rows=0)
        nid+=1; tables.append(rec); built=False
    else: built=True
    got={(c['row'],c['col']):c for c in rec['cells']}
    ok=sum((c['r'],c['c']) in got and norm(got[(c['r'],c['c'])]['text'])==norm(c['text']) for c in ref['cells'])
    sp=lambda cs,a,b,d,e:{(c[a],c[b],c[d],c[e]) for c in cs if c[d]>1 or c[e]>1}
    exact=built and ok==len(ref['cells'])==len(rec['cells']) and sp(ref['cells'],'r','c','rs','cs')==sp(rec['cells'],'row','col','row_span','col_span')
    cmp.append(dict(rid=rid,table_id=rec['region_id'],page=ref['page'],image=ref['image_table'] and rid!=6815,built=built,cells_right=ok,cells=len(ref['cells']),exact=bool(exact),
                    header_ref=ref['header_rows'],header_built=rec['header_rows'] if built else None,shape_ref=[ref['nrows'],ref['ncols']],shape_built=list(shp(rec)[:2]) if built else None))
    image=ref['image_table'] and rid!=6815
    if rid==8423: image=True
    # replace with the reference grid
    auto_cells=rec['cells']; cells=[]
    for c in ref['cells']:
        cells.append(dict(row=c['r'],col=c['c'],row_span=c['rs'],col_span=c['cs'],box=c.get('box'),text=c['text'],verified=False if image else 'reference',word_ids=[]))
    if not image:
        words=rec['words']; key={(tuple(w['bbox']),w['text']):w['id'] for w in words}
        if ref['mode']=='geometry':
            rw=refwords(rid)
            for c,n in zip(ref['cells'],cells):
                n['word_ids']=[key[(tuple(rw[i]['bbox']),rw[i]['text'])] for i in c['word_ids'] if (tuple(rw[i]['bbox']),rw[i]['text']) in key]
        else:                       # typed reference with a text layer (p340): take boxes and words from the identical auto cells
            am={(c['row'],c['col']):c for c in auto_cells}
            for n in cells:
                a=am.get((n['row'],n['col']))
                if a and norm(a['text'])==norm(n['text']): n['word_ids']=a['word_ids']; n['box']=a['box']
        used={i for n in cells for i in n['word_ids']}
        rec['outside_words']=[dict(id=w['id'],text=w['text'],reason='inside the table box, not in the reference grid') for w in words if w['id'] not in used]
    else:
        rec['outside_words']=[dict(id=w['id'],text=w['text'],reason='text-layer words around an image table') for w in rec['words']]
    rec.update(cells=cells,header_rows=ref['header_rows'],grid_source='reference',verified='reference',image_table=image)
    rec['notes']=[n for n in rec['notes'] if not n.startswith(('box extended','read from'))]+['reference grid of step 3a used'+(' (typed from the image; cells not verified)' if image else '')]
    if rid==6871: rec['notes'].append("cell [0,1]: a clipped text-layer glyph 'n' is not printed and not in the cell text")
    if ref.get('notes'): rec['notes'].append(ref['notes'])
# ---- continuations
def at_top_t(t):
    return not any(x['page']==t['page'] and x['type'] not in ('page_header','page_footer','picture','page_background') and x['b']<=t['box'][1]+2 and x['region_id']!=t['region_id'] and x.get('parent_id') is None for x in R.values())
def colx(t):
    cs=[dict(c=c['col'],box=c['box']) for c in t['cells']]
    return dict(page=t['page'],box=t['box'],cells=cs,n_cols=shp(t)[1])
bypage=collections.defaultdict(list)
for t in tables: bypage[t['page']].append(t)
links=[]; near=[]
for t in sorted(tables,key=lambda t:(t['page'],t['box'][1])):
    prev=bypage.get(t['page']-1)
    if not prev or not at_top_t(t) or not t['cells']: continue
    p=max(prev,key=lambda x:x['box'][3])
    if t['header_rows'] or not p['cells']: continue
    how=None
    if not t['image_table'] and not p['image_table']:
        try:
            if same_cols(colx(p),colx(t)): how='same column x positions (<=5 pt)'
        except ValueError: pass
    elif t.get('continuation_seen') and shp(p)[1]==shp(t)[1]: how='seen on the image, same number of columns'
    if how:
        t['continues_from']=p['region_id']; p['continues_to']=t['region_id']; links.append(dict(first=p['region_id'],next=t['region_id'],pages=[p['page'],t['page']],how=how))
    else: near.append(dict(region_id=t['region_id'],page=t['page'],previous=p['region_id'],cols=[shp(p)[1],shp(t)[1]]))
byid={t['region_id']:t for t in tables}
for a,b in ((6871,6873),(8420,8423)):  # missed by the rule; added after looking at both pages
    if byid[b]['continues_from'] is None:
        byid[b]['continues_from']=a; byid[a]['continues_to']=b; links.append(dict(first=a,next=b,pages=[byid[a]['page'],byid[b]['page']],how='added by hand after looking at both pages'))
        near[:]=[x for x in near if x['region_id']!=b]
for t in tables:
    if t['continues_from'] in byid:
        f=byid[t['continues_from']]
        while f['continues_from'] in byid: f=byid[f['continues_from']]
        if f['header_rows']: t['header_from']=dict(region_id=f['region_id'],header_rows=f['header_rows'])
NOT_TITLES={6039,6048,8321,8516}  # looked at on the page: body text, not a title (6039 is a lost table row)
# ---- captions
added=[]
for t in tables:
    ids={t['region_id']}|({t['parent_id']} if t['parent_id'] is not None else set())
    t['captions']=[x['region_id'] for x in R.values() if x.get('caption_of') in ids]
    if t['captions']: continue
    top=min(t['box'][1],t['t'])
    cand=[x for x in R.values() if x['page']==t['page'] and x['type'] in ('text','section_header','list_item','caption') and x.get('caption_of') is None
          and -3<=top-x['b']<=20 and min(x['r'],t['box'][2])>max(x['l'],t['box'][0]) and x['b']-x['t']<=30 and 3<len(x.get('text') or '')<=150 and not x['text'].rstrip().endswith('.')
          and x.get('parent_id') in (None,t['parent_id'])]
    cand=[x for x in cand if x['region_id'] not in NOT_TITLES]
    if cand:
        x=max(cand,key=lambda x:x['b']); t['captions_added']=[x['region_id']]; added.append(dict(caption_region=x['region_id'],caption_of=t['region_id'],page=t['page'],text=x['text']))
for t in tables:
    if t['region_id']==6041: t['notes'].append('INCOMPLETE: first row "1. Oxygen: SpO2 < 90% or Hypoxia sign" (regions 6040, 6039) is outside the table box and not in the cells')
for t in tables:
    if t['region_id']==8269: t['notes'].append('continues a table on p410 (picture region 8266) that was NOT built')
# ---- checks and write
fails=collections.defaultdict(list)
for t in tables:
    nr,nc,holes,over=shp(t) if t['cells'] else (0,0,0,0)
    t['n_rows'],t['n_cols']=nr,nc; t['header_row_index']=list(range(t['header_rows']))
    passed=[]; failed={}
    if t['cells']:
        (failed.__setitem__('same_columns_per_row',f'holes {holes}, overlaps {over}') if holes or over else passed.append('same_columns_per_row'))
    if t['words'] and not t['image_table']:
        n=collections.Counter(i for c in t['cells'] for i in c['word_ids']); n.update(o['id'] for o in t['outside_words'])
        miss=[w['text'] for w in t['words'] if n[w['id']]==0]; dup=[w['text'] for w in t['words'] if n[w['id']]>1]
        (failed.__setitem__('words_exactly_once',f'missing {miss[:8]} ({len(miss)}), twice {len(dup)}') if miss or dup else passed.append('words_exactly_once'))
    t['checks_passed']=passed; t['checks_failed']=failed
    for k in failed: fails[k].append((t['page'],t['region_id']))
tables.sort(key=lambda t:(t['page'],t['box'][1]))
drop=('words','continuation_seen','words_inside')
with open('out/tables_v1.jsonl','w') as f:
    for t in tables:
        o={k:v for k,v in t.items() if k not in drop}
        if 'words_inside' in t: o['words_inside']=t['words_inside']
        o['cells']=[{k:v for k,v in c.items() if k!='word_ids'} for c in t['cells']]
        f.write(json.dumps(o,ensure_ascii=False)+'\n')
# Rule A/B: addressing fields of map regions unchanged (continues_from is set here on purpose)
bad=[t['region_id'] for t in tables if t['region_id'] in R and any(t[k]!=R[t['region_id']].get(k) for k in ADDR if k!='continues_from')]
ids=set(R)|{t['region_id'] for t in tables}
badlink=[t['region_id'] for t in tables for k in ('parent_id','caption_of','continues_from','continues_to') if t.get(k) is not None and t[k] not in ids]
json.dump(dict(comparison=cmp,continuations=links,continuation_candidates_not_linked=near,captions_added=added,checks_failed=fails,addressing_changed=bad,bad_links=badlink),open(W+'/report.json','w'),indent=1,ensure_ascii=False)
print('tables',len(tables),'grid_source',dict(collections.Counter(t['grid_source'] for t in tables)),'verified',dict(collections.Counter(str(t['verified']) for t in tables)),'image',sum(t['image_table'] for t in tables))
print('cells',sum(len(t['cells']) for t in tables),'cells verified false',sum(c['verified'] is False for t in tables for c in t['cells']))
for g,sel in (('text',[c for c in cmp if not c['image']]),('image',[c for c in cmp if c['image']])):
    b=[c for c in sel if c['built']]
    print('ref',g,len(sel),'built',len(b),'cells right',sum(c['cells_right'] for c in sel),'/',sum(c['cells'] for c in sel),'mean acc',round(sum(c['cells_right']/c['cells'] for c in b)/len(b),3),'exact',sum(c['exact'] for c in sel),'header count right',sum(c['header_ref']==c['header_built'] for c in b),'/',len(b))
    for c in sel: print('   p%d %d %d/%d exact=%s hdr %s->%s shape %s->%s'%(c['page'],c['rid'],c['cells_right'],c['cells'],c['exact'],c['header_ref'],c['header_built'],c['shape_ref'],c['shape_built']))
print('continuations',[(l['pages'],l['first'],l['next']) for l in links]); print('not linked candidates',near)
print('captions added',len(added))
for a in added: print('   p%d %d->%d %s'%(a['page'],a['caption_region'],a['caption_of'],a['text'][:90]))
print('checks failed',{k:len(v) for k,v in fails.items()},dict(fails)); print('addressing changed',bad,'bad links',badlink,'empty tables',[(t['page'],t['region_id']) for t in tables if not t['cells']])
