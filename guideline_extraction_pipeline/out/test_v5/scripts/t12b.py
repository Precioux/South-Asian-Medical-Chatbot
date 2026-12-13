import csv,re,json,unicodedata,collections
def n(s): return re.sub(r'[\s\^_\-–−‐]','',unicodedata.normalize('NFKC',s or '')).lower()
R=[json.loads(l) for l in open('out/map_filled_v5.jsonl')]
bp=collections.defaultdict(list)
for r in R:
    bp[r['page']]+= [r['text'] or '',r.get('ocr_text') or '',r.get('text_inside') or '']+[c['text'] for c in (r.get('cells') or [])]
rows=list(csv.DictReader(open('out/guideline_errata_v3.csv',encoding='utf-8')))
for i,r in enumerate(rows,1):
    pp=[int(x) for x in r['page'].split('-')]
    big=n(' '.join(s for p in range(pp[0],pp[-1]+1) for s in bp[p]))
    parts=[x for x in re.split(r'[;"]|\.\.\.|\n',r['printed']) if len(n(x))>=4]
    f=[n(x) in big for x in parts]
    if not all(f): print(i,r['page'],[ (x[:40],ok) for x,ok in zip(parts,f) if not ok])
