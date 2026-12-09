import csv,re,pymupdf,unicodedata
doc=pymupdf.open('../data/source.pdf')
rows=list(csv.DictReader(open('out/guideline_errata_v3.csv',encoding='utf-8')))
norm=lambda s:re.sub(r'\s+','',unicodedata.normalize('NFKC',s)).lower().replace('–','-').replace('−','-').replace('≥','>=').replace('≤','<=')
nf=[]
for i,r in enumerate(rows,1):
    pages=[int(x) for x in re.split('[-,]',r['page'])]
    if len(pages)==2 and r['page'].count('-')==1: pages=list(range(pages[0],pages[1]+1))
    txt=norm(' '.join(doc[p-1].get_text() for p in pages))
    frags=re.findall(r'"([^"]{2,80})"|“([^”]{2,80})”|\'([^\']{3,80})\'',r['printed'])
    frs=[next(x for x in f if x) for f in frags]
    if not frs: frs=[r['printed'][:40]]
    res=[(f[:40],norm(f) in txt) for f in frs]
    ok=any(x for _,x in res)
    print(i,r['page'],'OK' if ok else 'NOT FOUND',res[:3])
    if not ok: nf.append(i)
print('rows',len(rows),'no fragment found in PDF text of the page:',nf)
