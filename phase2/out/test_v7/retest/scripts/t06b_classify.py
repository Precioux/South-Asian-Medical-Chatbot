import csv,re,collections,difflib
rows=list(csv.DictReader(open('out/test_v7/retest/t06_inregion_order.csv')))
MARK=re.compile(r'^(?:\(?[0-9]{1,2}[\.\)\-]|\(?[a-zA-Z][\.\)\-]|\(?[ivxIVX]{1,5}[\.\)\-]|[•▪■□◦‣\-–—o❖➢✓√§*]|[^\w\s]{1,2}|[0-9]{1,2}|\+)$')
out=[];c=collections.Counter()
for r in rows:
    a=r['map_order'].split(); g=r['geometric_order'].split()
    def drop_one(seq,t):
        s=list(seq); s.remove(t) if t in s else None; return s
    kind='other words moved'
    if MARK.match(g[0]) and drop_one(a,g[0])==g[1:]: kind='only list marker/number moved from the start'
    elif sorted(a)!=sorted(g): kind='other words moved'
    num=bool(re.search(r'\d',' '.join(x for tag,i1,i2,j1,j2 in difflib.SequenceMatcher(a=a,b=g,autojunk=False).get_opcodes() if tag!='equal' for x in a[i1:i2]+g[j1:j2])))
    if kind=='other words moved' and num: kind='other words moved, a number involved'
    elif kind=='other words moved' and any(ch in ' '.join(a) for ch in '<>≤≥'): kind='other words moved, comparator in region'
    r['class']=kind; c[kind]+=1; out.append(r)
w=csv.DictWriter(open('out/test_v7/retest/t06_inregion_order.csv','w',newline=''),fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
print(c)
for r in out:
    if r['class']!='only list marker/number moved from the start':
        a=r['map_order'].split(); g=r['geometric_order'].split()
        i=next((i for i,(x,y) in enumerate(zip(a,g)) if x!=y),0)
        print(r['page'],r['region_id'],r['class'][-8:],'|MAP',' '.join(a[max(0,i-3):i+6])[:75],'|PRINT',' '.join(g[max(0,i-3):i+6])[:75])
