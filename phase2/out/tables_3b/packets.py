"""review packets per text table; 15 unflagged for the spot check (seed 7)."""
import sys,os,random; sys.path.insert(0,'out/tables_3b')
from lib import *
T=[t for t in json.load(open('out/tables_3b/auto.json')) if not t['image_table']]
unfl=sorted(t['region_id'] for t in T if not t['flagged'])
spot=sorted(random.Random(7).sample(unfl,15))
fl=sorted(t['region_id'] for t in T if t['flagged'])
for t in T:
    d=f"{D}/pkg/{t['region_id']}"; os.makedirs(d,exist_ok=True)
    draw(dict(t,cells=[]),d+'/page.png',dpi=170)
    draw(t,d+'/auto.png',dpi=110)
    pm,_=pm_grid(t['page'],t['box'])
    txt=f"region {t['region_id']} page {t['page']} box(pt) {[round(v,1) for v in t['box']]}\nfailed checks: {t.get('failed_detail')}\n\n== AUTO grid ({t['grid_source']}) {t['n_rows']}x{t['n_cols']} header_rows={t['header_rows']}\n{grid_text(t)}\nmissing word ids {t['missing']} twice {t['dup']}\n"
    if pm and t['source']!='table_in_picture':
        pm=fill_holes(pm); m,dd=assign(pm,t['words']); nr,nc=shape(pm)[:2]
        draw(dict(t,cells=pm),d+'/pm.png',dpi=110,color=(0,150,0))
        txt+=f"\n== PYMUPDF grid {nr}x{nc} (words missing {len(m)})\n{grid_text(dict(cells=pm))}\n"
    open(d+'/info.txt','w').write(txt)
    json.dump(t['words'],open(d+'/words.json','w'),ensure_ascii=False)
json.dump(dict(seed=7,spot=spot,flagged=fl),open(D+'/review_lists.json','w'))
print('spot',[(r,next(t['page'] for t in T if t['region_id']==r)) for r in spot]); print('flagged',len(fl),fl)
