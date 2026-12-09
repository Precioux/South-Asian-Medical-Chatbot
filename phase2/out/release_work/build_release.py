"""Step 10: copy the final files to out/release_v1/ (refuses to overwrite) and write MANIFEST.csv (sha256 of every file).
usage (senv, from phase2/): build_release.py   README.md is written by hand beforehand into out/release_work/README.md and copied.
Files: map_filled_v7.jsonl, tables_v8.jsonl, figures_v3.jsonl (+ figures_v3/webp/*.webp), chunks_v5_256.jsonl (image_path of figure chunks -> .webp), guideline_errata_v3.csv,
excluded_v3.csv, id_map_v5.csv, tables_v5_images/*.png (the 5 table pictures that show_image_only chunks point to), sections.json (TOC), README.md, MANIFEST.csv"""
import os,sys,json,shutil,hashlib,csv,re
R='out/release_v1'; assert not os.path.exists(R),R
os.makedirs(f'{R}/figures_v3/webp'); os.makedirs(f'{R}/tables_v5_images')
cp=lambda a,b:shutil.copy(a,f'{R}/{b}')
for f in ('tables_v8.jsonl','guideline_errata_v3.csv','excluded_v3.csv','id_map_v5.csv'): cp(f'out/{f}',f)
for f in ('map_filled_v7.jsonl','figures_v3.jsonl'):      # image paths relative to the release folder; PNGs are not shipped (image_png -> null)
    with open(f'{R}/{f}','w',encoding='utf-8') as fo:
        for l in open(f'out/{f}',encoding='utf-8'):
            r=json.loads(l)
            if 'image_webp' in r and r['image_webp']: r['image_webp']=re.sub(r'^out/','',r['image_webp'])
            if 'image_png' in r: r['image_png']=None
            fo.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
for f in sorted(os.listdir('out/figures_v3/webp')): cp(f'out/figures_v3/webp/{f}',f'figures_v3/webp/{f}')
for f in sorted(os.listdir('out/tables_v5_images')): cp(f'out/tables_v5_images/{f}',f'tables_v5_images/{f}')
cp('../out/pipeline/stage4_chunk/sections.json','sections.json'); cp('out/release_work/README.md','README.md'); cp('out/release_work/TEST_SUMMARY.md','TEST_SUMMARY.md')
n=0
with open(f'{R}/chunks_v5_256.jsonl','w',encoding='utf-8') as fo:
    for l in open('out/chunks_v5_256.jsonl',encoding='utf-8'):
        c=json.loads(l)
        if c.get('image_path') and c['image_path'].startswith('figures_v3/png/'):
            c['image_path']=re.sub(r'^figures_v3/png/(\d+)\.png$',r'figures_v3/webp/\1.webp',c['image_path']); n+=1
        fo.write(json.dumps(c,ensure_ascii=False,separators=(',',':'))+'\n')
print('figure chunks with image_path rewritten to webp:',n)
rows=[]
for d,_,fs in os.walk(R):
    for f in fs:
        p=os.path.join(d,f)
        if f=='MANIFEST.csv': continue
        rows.append((os.path.relpath(p,R),os.path.getsize(p),hashlib.sha256(open(p,'rb').read()).hexdigest()))
rows.sort()
with open(f'{R}/MANIFEST.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['path','bytes','sha256']); w.writerows(rows)
print(len(rows),'files')
