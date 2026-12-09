"""Step 12: figure titles printed next to a figure -> map_filled_v8.jsonl and figures_v4.jsonl.  usage (senv, from phase2/): apply13.py [outdir]
Titles were chosen by eye on the page images (list below); the text is the text-layer text of the region. Only picture regions change; caption_region_ids (chunk routing) stays."""
import sys,os,json,re
OUT=sys.argv[1] if len(sys.argv)>1 else 'out'
load=lambda p:[json.loads(l) for l in open(p,encoding='utf-8') if l.strip()]
M=load('out/map_filled_v7.jsonl'); by={r['region_id']:r for r in M}; F=load('out/figures_v3.jsonl')
def region(page,start):
    h=[r['region_id'] for r in M if r['page']==page and (r.get('text') or '').startswith(start) and not r['excluded']]
    assert len(h)==1,(page,start,h); return h[0]
# figure id -> title region id
T={1663:1662,1675:1676,3242:3241,3245:3244,3253:3252,3254:3252,3271:3269,3272:3270,4177:region(211,'Algorithm: Diagnosis of Right'),4375:4372,4431:4432,4553:4552,
   5440:5439,5441:5439,5442:5439,5513:5512,6713:6712,6815:6814,6970:6969,8050:8049,8689:8688,8709:8708,8724:8723}
def title(rid):
    s=re.sub(r'\s+',' ',by[rid]['text']).strip()
    return re.sub(r'^\d\.\s+','',s).rstrip(' :')      # list number and trailing colon are not part of the title
for p,rid in T.items():
    assert by[p]['type']=='picture' and abs(by[p]['page']-by[rid]['page'])<=1 and by[p]['section_number']==by[rid]['section_number'] and not by[rid]['excluded'],(p,rid)
def upd(r):
    rid=T.get(r['region_id'])
    if rid is None: return r
    n=dict(r); n['caption_text_v7']=r.get('caption_text'); n['caption_source_v7']=r.get('caption_source'); n['title_is_real_v7']=r.get('title_is_real')
    n['caption_text']=title(rid); n['caption_source']='text_layer'; n['title_is_real']=True; n['title_region_ids']=[rid]
    return n
for name,src in (('map_filled_v8.jsonl',M),('figures_v4.jsonl',F)):
    path=f'{OUT}/{name}'; assert not os.path.exists(path),path
    new=[upd(r) if r['type']=='picture' else r for r in src]
    for a,b in zip(src,new):           # Rule A/B
        for k in a:
            if k not in('caption_text','caption_source','title_is_real'): assert a[k]==b[k],(a['region_id'],k)
    ids={r['region_id'] for r in M}
    for k in ('parent_id','caption_of','continues_from','docling_ref'):
        assert sum(r.get(k) is not None for r in src)==sum(r.get(k) is not None for r in new)
    assert all(b.get(k) is None or b[k] in ids for b in new for k in ('parent_id','caption_of','continues_from'))
    with open(path,'w',encoding='utf-8') as f:
        for r in new: f.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
    print(path,len(new))
json.dump({p:dict(page=by[p]['page'],title_region=rid,title_page=by[rid]['page'],old=by[p].get('caption_text'),old_source=by[p].get('caption_source'),new=title(rid)) for p,rid in T.items()},
          open(('out/chunk_v6_work' if OUT=='out' else OUT)+'/figure_titles.json','w'),indent=1,ensure_ascii=False)
