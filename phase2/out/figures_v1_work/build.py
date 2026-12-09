import sys,os,re,json,shutil,difflib,collections
sys.path.insert(0,'out/figures_v1_work')
from common import *
from titles import *
from PIL import Image
W='out/figures_v1_work'
SEC=json.load(open('../out/pipeline/stage4_chunk/sections.json'))['sections']
norm=lambda s:re.sub(r'[^a-z0-9]','',s.lower())
starts=[]
for s in SEC:
    h=[r for r in PAGE[s['start_page']] if norm(s['heading_line']) in norm(r.get('text') or '')]
    starts.append(((s['start_page'],min(r['t'] for r in h) if h else 0),s))
def section(r):
    cur=None
    for k,s in starts:
        if k<=(r['page'],r['t']+1): cur=s
    return cur
MAPLINK=collections.defaultdict(list)
for r in R:
    if r.get('caption_of') is not None: MAPLINK[r['caption_of']].append(r['region_id'])
TXT=lambda i:(BY[i].get('text') or '').strip()
NUM_RE=re.compile(r'(?<![a-z])(figure|fig|algorithm|graphic)s?(?![a-z])\.?[\s_\-:(]*(\d{1,2})(?!\d)',re.I)
LABEL={'figure':'figure','fig':'figure','algorithm':'algorithm','graphic':'graphic'}

def level1(rid):
    if rid in CAPTION_FIX: return CAPTION_FIX[rid]
    ids=[i for i in MAPLINK[rid] if BY[i]['type']!='section_header' and TXT(i)]
    if ids: return ids
    p=BY[rid]; used={i for k,v in MAPLINK.items() if k!=rid for i in v}
    near=[(max(p['t']-r['b'],r['t']-p['b']),r['region_id']) for r in PAGE[p['page']]
          if r['region_id'] not in used and CAP_RE.match((r.get('text') or '').strip()) and inter(p,r)>0
          and (-5<=p['t']-r['b']<=60 or -5<=r['t']-p['b']<=60)]
    return [min(near)[1]] if near else []

def inside(p,r):
    x,y=(r['l']+r['r'])/2,(r['t']+r['b'])/2
    return p['l']<=x<=p['r'] and p['t']<=y<=p['b']

def ocr(rid):
    f=f'{W}/ocr/{rid}.json'
    j=json.load(open(f)); assert j['error'] is None,(rid,j['error'])
    return (j['text'] or '').strip()

def confirm(title,text):
    a,b=norm(title),norm(text)
    if not a: return 0
    m=difflib.SequenceMatcher(None,a,b,autojunk=False).find_longest_match(0,len(a),0,len(b))
    if m.size==len(a): return 1.0
    sm=difflib.SequenceMatcher(None,a,b,autojunk=False)
    return round(sum(x.size for x in sm.get_matching_blocks() if x.size>=3)/len(a),2)

os.makedirs('out/figures_v1/png',exist_ok=True); os.makedirs('out/figures_v1/webp',exist_ok=True)
out=[]; cap_regions=set()
for m in PICS:
    rid=m['region_id']; p=BY[rid]; cls=CLS[rid]; s=section(p)
    o=dict(p)
    o.update(figure_class=cls,class_3c=m['class_3c'],nested_in=nested_in(rid),
             section_number=s and s['number'],section_title=s and s['title'],
             map_caption_region_ids=MAPLINK[rid])
    ids=level1(rid); text=source=None; cids=[]
    if ids: text='; '.join(TXT(i) for i in ids); source='text_layer'; cids=ids
    if rid in FIG:
        inside_regs=sorted([r for r in PAGE[p['page']] if r['type'] not in('picture','page_background','table') and (r.get('text') or '').strip()
                      and inside(p,r) and r['region_id'] not in cids],key=lambda r:r['order'])
        ti='\n'.join(r['text'] for r in inside_regs) or (p.get('picture_text') or '')
        o['text_inside']=ti or None
        o['text_inside_region_ids']=[r['region_id'] for r in inside_regs]
        o['ocr_text']=None
        if len(ti.split())<5:
            o['ocr_text']=ocr(rid) or None; o['ocr_verified']=False; o['ocr_use']='search_only'
        if text is None and rid in IN_IMAGE:
            text=IN_IMAGE[rid]; source='in_image'
            src=IN_IMAGE_SOURCE_RID.get(rid,rid)
            o['in_image_match']=confirm(text,ocr(src)+' '+(ti if src==rid else ''))
            if src!=rid: o['caption_image_region_id']=src
        if text is None:
            hid=HEADING_FIX.get(rid)
            if hid is None:
                hs=[r for r in PAGE[p['page']] if r['type']=='section_header' and r['b']<=p['t']+8 and (r.get('text') or '').strip()]
                if hs: hid=max(hs,key=lambda r:r['b'])['region_id']
            if hid is not None:
                text=TXT(hid); source='heading'; cids=[hid]; o['heading_gap_pt']=round(p['t']-BY[hid]['b'],1)
        if text is None and s: text=s['title']; source='section'
        Image.open(f'{W}/crops/{rid}.png').save(f'out/figures_v1/png/{rid}.png',optimize=True)
        Image.open(f'{W}/crops/{rid}.png').convert('RGB').save(f'out/figures_v1/webp/{rid}.webp',quality=80,method=6)
        o['image_png']=f'out/figures_v1/png/{rid}.png'; o['image_webp']=f'out/figures_v1/webp/{rid}.webp'
        o['image_dpi']=200; o['image_margin_pt']=6
    cap_regions.update(cids)
    n=NUM_RE.search(text) if text else None
    o.update(caption_text=text,caption_source=source,caption_region_ids=cids,
             figure_label=n and LABEL[n.group(1).lower()],figure_number=n and int(n.group(2)),referenced_by=[])
    if rid==7132: o['render_note']='labels are cut or missing in the rendered page (e.g. "Di"); checked with PyMuPDF only'
    out.append(o)
F={o['region_id']:o for o in out}

# references
LIST_RE=re.compile(r'(?<![a-z])(figure|fig|algorithm|graphic)s?(?![a-z])\.?[\s_\-:(]*(\d{1,2}(?:\s*(?:,|and|&)\s*\d{1,2})*)(?!\d)',re.I)
text_rows=[]; mentions=[]
for r in R:
    o=dict(r); refs=[]
    t=r.get('text') or ''
    rid=r['region_id']
    if t and r['type'] not in('picture','page_background','table','document_index') and rid not in cap_regions and r.get('caption_of') is None and not CAP_RE.match(t.strip()):
        s=section(r)
        for mm in LIST_RE.finditer(t):
            lab=LABEL[mm.group(1).lower()]
            for num in map(int,re.findall(r'\d+',mm.group(2))):
                cand=[x for x in out if x['figure_label']==lab and x['figure_number']==num and s and x['section_number']==s['number']]
                # a number printed in the page text wins over a number printed inside a reproduced image
                if any(x['caption_source']=='text_layer' for x in cand): cand=[x for x in cand if x['caption_source']=='text_layer']
                status='resolved' if len(cand)==1 else ('unresolved' if not cand else 'ambiguous')
                ref=dict(mention=mm.group(0),label=lab,number=num,status=status,targets=[x['region_id'] for x in cand])
                refs.append(ref); mentions.append(dict(page=r['page'],region_id=rid,section=s and s['number'],context=t[max(0,mm.start()-60):mm.end()+40],**ref))
                if status=='resolved': cand[0]['referenced_by'].append(dict(region_id=rid,page=r['page'],mention=mm.group(0)))
    if refs: o['refs']=refs
    text_rows.append(o)

# Rule A / B
ADDR=['page','l','t','r','b','region_id','docling_ref','parent_id','caption_of','continues_from']
for o in out+text_rows:
    src=BY[o['region_id']]
    assert all(o.get(k)==src.get(k) for k in ADDR)
    assert all(o[k]==v for k,v in src.items())
assert len(text_rows)==len(R)
for k in ('parent_id','caption_of','continues_from'):
    assert all(o.get(k) is None or o[k] in BY for o in text_rows)
open('out/figures_v1.jsonl','w').write(''.join(json.dumps(o,ensure_ascii=False)+'\n' for o in out))
open('out/page_text_v6.jsonl','w').write(''.join(json.dumps(o,ensure_ascii=False)+'\n' for o in text_rows))
fig=[F[i] for i in FIG]
size=lambda e:sum(os.path.getsize(f'out/figures_v1/{e}/{i}.{e}') for i in FIG)
rep=dict(pictures=len(out),classes=collections.Counter(CLS.values()),changed={str(k):[m['class_3c'],CLS[k]] for m in PICS for k in [m['region_id']] if CLS[k]!=m['class_3c']},
 figures=len(fig),caption_source=collections.Counter(str(o['caption_source']) for o in fig),no_caption=[o['region_id'] for o in fig if not o['caption_text']],
 numbered=sum(o['figure_number'] is not None for o in fig),nested=sum(o['nested_in'] is not None for o in fig),
 text_inside=sum(bool(o['text_inside']) for o in fig),ocr_text=sum(bool(o['ocr_text']) for o in fig),
 both=sum(bool(o['text_inside']) and bool(o['ocr_text']) for o in fig),neither=[o['region_id'] for o in fig if not o['text_inside'] and not o['ocr_text']],
 mentions=len(mentions),mention_status=collections.Counter(m['status'] for m in mentions),png_bytes=size('png'),webp_bytes=size('webp'),
 low_title_match={o['region_id']:o['in_image_match'] for o in fig if o.get('in_image_match',1)<0.9},mention_list=mentions)
json.dump(rep,open(f'{W}/report.json','w'),ensure_ascii=False,indent=1)
print(json.dumps({k:v for k,v in rep.items() if k!='mention_list'},ensure_ascii=False))
for m in mentions: print(m['status'][:5],'p%d'%m['page'],'s%s'%m['section'],m['targets'],repr(m['context']))
