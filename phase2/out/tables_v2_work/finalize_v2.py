"""Step 3c: out/tables_v2.jsonl = v1 + 5 tables from pictures + continuations + p296 first row. v1 is not touched."""
import sys,json,copy,collections,os,hashlib
sys.path.insert(0,'out/tables_3b')
from lib import *
W='out/tables_v2_work'; R=regions()
V1=[json.loads(l) for l in open('out/tables_v1.jsonl')]
T=copy.deepcopy(V1); by={t['region_id']:t for t in T}
ADDR=['page','l','t','r','b','region_id','docling_ref','parent_id','caption_of','continues_from']
nid=max(list(R)+list(by))+1; new={}
for m in json.load(open(W+'/img_crops/manifest.json')):
    pic=R[m['region_id']]; j=json.load(open(f"{W}/img/{m['region_id']}.json")); assert j['is_table']
    box=[pic['l'],pic['t'],pic['r'],pic['b']]
    t=dict(page=pic['page'],l=pic['l'],t=pic['t'],r=pic['r'],b=pic['b'],region_id=nid,docling_ref=None,parent_id=pic['region_id'],caption_of=None,continues_from=None,
        type='table',source='table_from_picture',order=pic.get('order'),text='',box=box,image_table=True,continues_to=None,header_from=None,
        notes=['read from the page image by Claude Code (MinerU draft); '+('checked by a second sub-agent' if os.path.exists(f"{W}/imgcheck/{m['region_id']}.json") else 'NOT independently checked')+'; show the image'],
        outside_words=[],captions=[r['region_id'] for r in R.values() if r.get('caption_of')==pic['region_id']],captions_added=[8265] if m['region_id']==8266 else [],
        grid_source='image_table',verified=False,header_rows=j['header_rows'],
        cells=[dict(row=c['r'],col=c['c'],row_span=c['rs'],col_span=c['cs'],box=None,text=c['text'],verified=False) for c in j['cells']])
    T.append(t); by[nid]=t; new[m['region_id']]=nid; nid+=1
# continuations
links=[(new[8266],8269),(8280,new[8282]),(8432,new[8434])]
for a,b in links:
    assert by[a]['continues_to'] is None and by[b]['continues_from'] is None and by[b]['header_rows']==0
    by[a]['continues_to']=b; by[b]['continues_from']=a
for t in T:
    if t['continues_from'] in by:
        f=by[t['continues_from']]
        while f['continues_from'] in by: f=by[f['continues_from']]
        t['header_from']=dict(region_id=f['region_id'],header_rows=f['header_rows']) if f['header_rows'] else None
by[8269]['notes']=[n for n in by[8269]['notes'] if 'NOT built' not in n]
# p296 first row, from the text layer
t=by[6041]; box=[t['box'][0],643.0,t['box'][2],t['box'][3]]; split=t['cells'][0]['box'][2]; bottom=t['cells'][0]['box'][1]
add=[dict(row=0,col=0,row_span=1,col_span=1,box=[t['cells'][0]['box'][0],643.0,split,bottom],verified='auto'),
     dict(row=0,col=1,row_span=1,col_span=1,box=[split,643.0,t['cells'][1]['box'][2],bottom],verified='auto')]
for c in add: c['text']=join([w for w in words_in(296,box,0) if inside(w['bbox'],c['box'])])
assert [c['text'] for c in add]==['1. Oxygen:','SpO2 < 90% or Hypoxia sign'],add
for c in t['cells']: c['row']+=1
t['cells']=add+t['cells']; t['box']=box; t['n_rows']+=1
ws=words_in(296,box); t['words_inside']=dict(count=len(ws),words=[dict(x0=w['bbox'][0],y0=w['bbox'][1],x1=w['bbox'][2],y1=w['bbox'][3],text=w['text']) for w in ws])
have=collections.Counter(w for c in t['cells'] for w in c['text'].split()); need=collections.Counter(w for x in ws for w in x['text'].split())
assert have==need,(need-have,have-need)
t['notes']=[n for n in t['notes'] if not n.startswith('INCOMPLETE')]+['step 3c: first row added from the text layer and box top moved 664.1 -> 643.0 (row 1 has no ruling line above it, so Docling started the table at the line below it and labelled the row as formula 6040 + text 6039); rows 1.. are the reference grid']
for k in ('formula',): pass
# checks
fails=collections.defaultdict(list)
for t in T:
    nr,nc,holes,over=shape([dict(r=c['row'],c=c['col'],rs=c['row_span'],cs=c['col_span']) for c in t['cells']])
    if t['source']=='table_from_picture':
        t['n_rows'],t['n_cols']=nr,nc; t['header_row_index']=list(range(t['header_rows']))
        t['checks_passed']=[] if holes or over else ['same_columns_per_row']; t['checks_failed']={'same_columns_per_row':f'holes {holes}, overlaps {over}'} if holes or over else {}
    assert (nr,nc)==(t['n_rows'],t['n_cols']),t['region_id']
    for k in t['checks_failed']: fails[k].append((t['page'],t['region_id']))
T.sort(key=lambda t:(t['page'],t['box'][1]))
with open('out/tables_v2.jsonl','w') as f:
    for t in T: f.write(json.dumps(t,ensure_ascii=False)+'\n')
# Rule A / B
ids=set(R)|set(by)
assert len(by)==len(T)
for o in V1:
    n=by[o['region_id']]
    assert set(o)<=set(n),(o['region_id'],set(o)-set(n))
    ch=[k for k in o if o[k]!=n[k]]
    allowed={'continues_from','continues_to','header_from','notes'}|({'box','cells','n_rows','words_inside'} if o['region_id']==6041 else set())
    assert set(ch)<=allowed,(o['region_id'],ch)
bad=[t['region_id'] for t in T if t['region_id'] in R and any(t[k]!=R[t['region_id']].get(k) for k in ADDR if k!='continues_from')]
badlink=[t['region_id'] for t in T for k in ('parent_id','caption_of','continues_from','continues_to') if t.get(k) is not None and t[k] not in ids]
badlink+=[x for t in T for x in t['captions']+t['captions_added'] if x not in ids]
print('new',new)
print('tables',len(T),'grid_source',dict(collections.Counter(t['grid_source'] for t in T)),'verified',dict(collections.Counter(str(t['verified']) for t in T)))
print('image tables',sum(t['image_table'] for t in T),'cells',sum(len(t['cells']) for t in T),'verified false',sum(c['verified'] is False for t in T for c in t['cells']))
print('tables with continues_from',sum(t['continues_from'] is not None for t in T),'header_from',sum(bool(t['header_from']) for t in T))
print('checks failed',dict(fails),'addressing changed',bad,'bad links',badlink)
print('v1 md5',hashlib.md5(open('out/tables_v1.jsonl','rb').read()).hexdigest())
