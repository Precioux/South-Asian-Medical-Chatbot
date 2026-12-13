"""Step 10 part 1: map_filled_v7.jsonl, tables_v8.jsonl, figures_v3.jsonl (+ out/figures_v3/{png,webp}), excluded_v3.csv from map_filled_v6 / tables_v7 / figures_v2 / excluded_v2.csv.
usage: apply12.py [outdir] (run from phase2/, senv). Refuses to overwrite in out/. Needs out/fix_v12_work/ocr/*.tsv (run_ocr.sh), ocr2/*.tsv (ocr2.py) and boxes.py/boxes2.py (Tesseract 5.5.4).
 a cell boxes of the 34 image tables (boxes2.locate: Tesseract words aligned with the cell texts; empty cells from row/column bands; clamped to the table box)
 b note of the unresolved "Table 6" mention (2307)  c hidden region 4730 in the excluded list  d figure crops without neighbouring text"""
import sys,os,json,csv,copy,re,shutil,collections
sys.path.insert(0,'out/fix_v12_work')
import pymupdf
from PIL import Image
from boxes2 import locate
OUT=sys.argv[1] if len(sys.argv)>1 else 'out'; LOG='out/fix_v12_work' if OUT=='out' else OUT
FIN=[f'{OUT}/{k}' for k in ('map_filled_v7.jsonl','tables_v8.jsonl','figures_v3.jsonl','excluded_v3.csv')]
if OUT=='out':
    for f in FIN: assert not os.path.exists(f),f
os.makedirs(OUT,exist_ok=True)
load=lambda p:[json.loads(l) for l in open(p,encoding='utf-8') if l.strip()]
M0=load('out/map_filled_v6.jsonl'); T0=load('out/tables_v7.jsonl'); F0=load('out/figures_v2.jsonl')
M={r['region_id']:copy.deepcopy(r) for r in M0}; order0=[r['region_id'] for r in M0]; O={r['region_id']:r for r in M0}
log=collections.defaultdict(list)
# a cell boxes
T=[]; left=[]
for t in T0:
    t=copy.deepcopy(t)
    if any(not c.get('box') for c in t['cells']):
        res,st=locate(t); n=0
        for c in t['cells']:
            k=(c['row'],c['col'])
            if not c.get('box') and k in res:
                c['box']=[round(v,2) for v in res[k][0]]; c['box_source']=res[k][1]; n+=1
        t['cell_boxes']='Tesseract 5.5.4 (eng; page psm 6, or table crop at 400 dpi psm 4 or 11, the pass that locates most cells) word boxes aligned with the cell texts; box_source: ruled_lines = rectangle between the ruling lines (line count = grid), ocr_words = union of the matched words, row_col_lines = empty cell from column x row bands'
        mr=M[t['region_id']]
        for c in mr['cells']:
            k=(c['row'],c['col'])
            if not c.get('box') and k in res: c['box']=[round(v,2) for v in res[k][0]]; c['box_source']=res[k][1]
        mr['cell_boxes']=t['cell_boxes']
        miss=[(c['row'],c['col'],c['text'][:40]) for c in t['cells'] if not c.get('box')]
        log['cell_boxes'].append(dict(table=t['region_id'],page=t['page'],cells=len(t['cells']),new=n,ocr=sum(1 for c in t['cells'] if c.get('box_source')=='ocr_words'),ruled=sum(1 for c in t['cells'] if c.get('box_source')=='ruled_lines'),row_col=sum(1 for c in t['cells'] if c.get('box_source')=='row_col_lines'),still_none=len(miss),empty_none=sum(1 for m in miss if not m[2])))
        # inside the grid box
        gl,gt,gr,gb=mr['grid_box']
        for c in t['cells']:
            if c.get('box') and c.get('box_source'): assert c['box'][0]>=gl-0.01 and c['box'][1]>=gt-0.01 and c['box'][2]<=gr+0.01 and c['box'][3]<=gb+0.01,(t['region_id'],c['box'])
    T.append(t)
# b
for x in M[2307]['refs']:
    if x.get('number')==6 or 'note_v6' in x:
        x['note_v6']=('unresolved: the mention "(Table 6)" cannot be resolved inside its own section 5 (p115-116 have Table-4 and Table-5; Table-5 "Indication of extracorporeal support" is probable but not assumed). '
                      'A caption "Table 6." exists on p458 (region 9137) but it is in another section, so no link is made.')
        log['note'].append(2307)
# c excluded list
rows=list(csv.DictReader(open('out/excluded_v2.csv',encoding='utf-8')))
have={int(r['region_id']) for r in rows}
for rid,r in M.items():
    if r['excluded'] and rid not in have:
        rows.append(dict(page=r['page'],region_id=rid,type=r['type'],reason=r['exclude_reason'],text=r['text'] or '')); log['excluded_added'].append((rid,r['page'],r['exclude_reason']))
# d figure crops
D=pymupdf.open('../data/source.pdf'); os.makedirs(f'{OUT}/figures_v3/png',exist_ok=True); os.makedirs(f'{OUT}/figures_v3/webp',exist_ok=True)
FIGS=[]; words_cache={}
for f in F0:
    f=copy.deepcopy(f); rid=f['region_id']
    if f.get('image_png'):
        pg=D[f['page']-1]; l,t_,r,b=f['l'],f['t'],f['r'],f['b']
        W=words_cache.setdefault(f['page'],pg.get_text('words'))
        def outside(clip):
            n=[]
            for w in W:
                cx,cy=(w[0]+w[2])/2,(w[1]+w[3])/2
                if pymupdf.Rect(w[:4]).intersects(clip) and not (l<=cx<=r and t_<=cy<=b): n.append(w[4])
            return n
        chosen=None
        for m in (6,3,0):
            clip=pymupdf.Rect(l-m,t_-m,r+m,b+m)&pg.rect
            if not outside(clip): chosen=m; break
        if chosen is None: chosen=0; clip=pymupdf.Rect(l,t_,r,b)&pg.rect
        # words cut by the picture box itself (partly inside the crop)
        cut=[w[4] for w in W if pymupdf.Rect(w[:4]).intersects(clip) and not clip.contains(pymupdf.Rect(w[:4])) and not (l<=(w[0]+w[2])/2<=r and t_<=(w[1]+w[3])/2<=b)]
        old=f['image_margin_pt']
        base=f"{rid}"
        if chosen!=old or outside(pymupdf.Rect(l-6,t_-6,r+6,b+6)&pg.rect):
            pg.get_pixmap(dpi=200,clip=clip).save(f'{OUT}/figures_v3/png/{base}.png')
            if chosen!=old: log['recrop'].append((rid,f['page'],old,chosen,outside(pymupdf.Rect(l-old,t_-old,r+old,b+old)&pg.rect)[:6]))
        else:
            shutil.copy(f'out/figures_v1/png/{base}.png',f'{OUT}/figures_v3/png/{base}.png')
        im=Image.open(f'{OUT}/figures_v3/png/{base}.png'); im.save(f'{OUT}/figures_v3/webp/{base}.webp',quality=80)
        f['image_png']=f'out/figures_v3/png/{base}.png'; f['image_webp']=f'out/figures_v3/webp/{base}.webp'; f['image_margin_pt']=chosen
        f['image_clip_pt']=[round(v,2) for v in clip]
        if cut: log['cut_by_box'].append((rid,f['page'],cut[:5]))
        mr=M[rid]; mr['image_png']=f['image_png']; mr['image_webp']=f['image_webp']; mr['image_margin_pt']=chosen
    FIGS.append(f)
# e list-marker glyph left in a caption (leading bullet, or the lone "o" bullet moved to the end of the line)
CAPPAT=re.compile(r'^[•o▪■➢●❖]\s+|\s+[•o▪■➢●❖]$')
def clean_cap(x): return CAPPAT.sub('',x) if isinstance(x,str) else x
for rid,r in M.items():
    v=r.get('caption_text')
    if isinstance(v,str) and CAPPAT.search(v): log['caption_marker'].append((rid,v,clean_cap(v))); r['caption_text']=clean_cap(v)
for t in T:
    v=t.get('caption_text')
    if isinstance(v,str) and CAPPAT.search(v): t['caption_text']=clean_cap(v)
for f in FIGS:
    v=f.get('caption_text')
    if isinstance(v,str) and CAPPAT.search(v): log['caption_marker'].append((f['region_id'],v,clean_cap(v))); f['caption_text']=clean_cap(v)
# Rule A/B
A=['page','l','t','r','b','region_id','docling_ref','parent_id','caption_of','continues_from']
for rid,r in M.items():
    for k in A: assert r.get(k)==O[rid].get(k),(rid,k)
    assert set(O[rid])<=set(r)
for k in ('parent_id','caption_of','continues_from','docling_ref'): assert sum(r.get(k) is not None for r in M.values())==sum(r.get(k) is not None for r in O.values())
def dump(path,rs):
    with open(path,'w',encoding='utf-8') as fo:
        for r in rs: fo.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
dump(FIN[0],[M[i] for i in order0]); dump(FIN[1],T); dump(FIN[2],FIGS)
with open(FIN[3],'w',newline='',encoding='utf-8') as fo:
    w=csv.DictWriter(fo,fieldnames=['page','region_id','type','reason','text']); w.writeheader(); w.writerows(rows)
json.dump(dict(log),open(f'{LOG}/changes12.json','w'),ensure_ascii=False,indent=1,default=str)
print({k:len(v) for k,v in log.items()})
