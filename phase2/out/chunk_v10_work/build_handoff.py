"""Builds out/handoff_part2/ (refuses to overwrite).  Run from phase2/."""
import json,os,shutil,csv,hashlib
R='out/handoff_part2'; assert not os.path.exists(R),R
C=[json.loads(l) for l in open('out/chunks_v10_256.jsonl',encoding='utf-8')]
os.makedirs(R)
shutil.copy('out/chunks_v10_256.jsonl',R); shutil.copy('out/guideline_errata_v5.csv',f'{R}/guideline_errata.csv'); shutil.copy('out/chunk_v10_work/handoff_README.md',f'{R}/README.md')
imgs=sorted({c['image_path'] for c in C if c['image_path']})
for p in imgs:
    os.makedirs(os.path.dirname(f'{R}/{p}'),exist_ok=True); shutil.copy(f'out/{p}',f'{R}/{p}')
files=sorted(os.path.relpath(os.path.join(d,f),R) for d,_,fs in os.walk(R) for f in fs)
with open(f'{R}/MANIFEST.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['path','bytes','sha256'])
    for p in files: b=open(f'{R}/{p}','rb').read(); w.writerow([p,len(b),hashlib.sha256(b).hexdigest()])
H=[json.loads(l) for l in open(f'{R}/chunks_v10_256.jsonl',encoding='utf-8')]
missing=[c['chunk_id'] for c in H if c['image_path'] and not os.path.isfile(f"{R}/{c['image_path']}")]
nerr=len(list(csv.DictReader(open(f'{R}/guideline_errata.csv',encoding='utf-8'))))
badid=[e for c in H for e in c['errata_ids'] if not 1<=int(e[1:])<=nerr]
print('chunks',len(H),'chunks with image',sum(bool(c['image_path']) for c in H),'distinct images',len(imgs),'missing',len(missing),'errata rows',nerr,'bad errata ids',len(badid))
print('files',len(files)+1,'MB',round(sum(os.path.getsize(os.path.join(d,f)) for d,_,fs in os.walk(R) for f in fs)/1e6,1))
assert not missing and not badid
