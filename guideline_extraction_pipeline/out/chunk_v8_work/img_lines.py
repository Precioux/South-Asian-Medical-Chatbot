"""OCR (Tesseract) every raster image that overlaps a table region and list lines whose words are mostly in no chunk text of that page. usage: img_lines.py chunks.jsonl out.json"""
import sys,json,re,io,os,subprocess,tempfile,pymupdf,collections
T='/mnt/__STORAGE__/scratch/__USERNAME__/miniconda3/envs/ocrenv/bin/tesseract'
env=dict(os.environ,TESSDATA_PREFIX='/mnt/__STORAGE__/scratch/__USERNAME__/models/tessdata')
C=[json.loads(l) for l in open(sys.argv[1])]; M=[json.loads(l) for l in open('out/map_filled_v8.jsonl')]
words=lambda s:re.findall(r'[a-z]{3,}',s.lower())
page=collections.defaultdict(set)
for c in C:
    for p in c['pdf_pages']: page[p]|=set(words(c['text']))
d=pymupdf.open('../data/source.pdf'); res=[]
for p in sorted({r['page'] for r in M if r['type']=='table' and not r['excluded']}):
    tabs=[pymupdf.Rect(r['l'],r['t'],r['r'],r['b']) for r in M if r['page']==p and r['type']=='table']
    for i in d[p-1].get_image_info():
        R=pymupdf.Rect(i['bbox'])
        if not any((R&t).get_area()>0.5*t.get_area() for t in tabs): continue
        with tempfile.NamedTemporaryFile(suffix='.png') as f:
            d[p-1].get_pixmap(dpi=300,clip=R+(-2,-2,2,2)).save(f.name)
            out=subprocess.run([T,f.name,'stdout','--psm','3'],env=env,capture_output=True,text=True).stdout
        for line in out.split('\n'):
            w=words(line)
            if len(w)>=2 and sum(x in page[p] or x in page[p-1] for x in w)<0.6*len(w): res.append((p,line.strip()))
json.dump(res,open(sys.argv[2],'w'),ensure_ascii=False,indent=0)
for r in res: print(*r)
