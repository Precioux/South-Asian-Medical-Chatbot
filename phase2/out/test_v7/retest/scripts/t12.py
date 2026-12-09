import csv,re,pymupdf,unicodedata
doc=pymupdf.open('../data/source.pdf')
def n(s): return re.sub(r'[\s\^_\-–−‐]','',unicodedata.normalize('NFKC',s)).lower().replace('ƒ','')
rows=list(csv.DictReader(open('out/guideline_errata_v3.csv',encoding='utf-8')))
print(len(rows),rows[0].keys())
res=[]
for i,r in enumerate(rows,1):
    pg=r['page']; pp=[int(x) for x in pg.split('-')]
    pages=range(pp[0],pp[-1]+1)
    pr=r['printed_page']
    okp = (pr==str(pp[0]-13)) or '-' in pg
    txt=n(' '.join(doc[p-1].get_text() for p in pages))
    pt=r['printed']
    parts=[x for x in re.split(r'[;"]|\.\.\.|\n',pt) if len(n(x))>=4]
    found=[n(x) in txt for x in parts]
    # footer page
    foot=''
    if 'footer' in r['table_or_text']: foot=doc[pp[0]-1].get_text()[-12:].strip()
    res.append((i,pg,pr,okp,found,parts[:2]))
    print(i,pg,pr,'pageok' if okp else 'PAGE?',found, [x[:30] for x in parts[:2]])
