import json,re,collections,difflib,random
C7=list(map(json.loads,open('out/chunks_v9_256.jsonl')));C6={c['chunk_id']:c for c in map(json.loads,open('out/chunks_v8_256.jsonl'))}
R={r['region_id']:r for r in map(json.loads,open('out/map_filled_v8.jsonl'))}
def flags(C):
    nc=set();oc=set()
    fig={r['region_id']:r for r in map(json.loads,open('out/figures_v4.jsonl'))}
    for c in C:
        if c['type']!='figure':continue
        cap=R[c['figure_id']].get('caption_text')
        gen=re.match(r'Figure in section \d+ \(.*\), page \d+$',c['text'])
        if not (c['text']==cap or gen or c['text'].startswith((cap or '#######')[:20])): nc.add(c['chunk_id'])
        ot=(fig.get(c['figure_id'],{}).get('ocr_text') or '')
        if ot and len(ot)>20 and ot[:40] in c['text']: oc.add(c['chunk_id'])
    return nc,oc
a=flags(C7);b=flags(list(C6.values()))
print('not caption/generic v8',len(a[0]),'new vs v6',a[0]-b[0],'gone',b[0]-a[0]);print('ocr-in-text v8',len(a[1]),'new',a[1]-b[1])
st=[c for c in C7 if c['type']=='figure' and c['chunk_id'] in C6 and c['search_text']!=C6[c['chunk_id']]['search_text']]
print('figure search_text changed',[c['chunk_id'] for c in st])
bad=collections.defaultdict(list)
for c in C7:
    s=c.get('search_text') or ''
    if c['type']!='figure':continue
    for k,p in (('token',r'<\|'),('html',r'</?[A-Za-z][^>]*>'),('newline',r'[\n\r]'),('latex/md',r'\\[A-Za-z]+|\$|\*\*')):
        if re.search(p,s):bad[k].append(c['chunk_id'])
    w=s.split()
    for n in range(1,9):
        if any(w[i:i+n]*4==w[i:i+4*n] for i in range(len(w)-4*n+1)): bad['repeat4'].append((c['chunk_id'],n));break
print(dict(bad))
v1={r['region_id']:r for r in map(json.loads,open('out/figures_v1.jsonl'))};v2={r['region_id']:r for r in map(json.loads,open('out/figures_v2.jsonl'))}
ch=[i for i in v1 if v1[i].get('ocr_text')!=v2[i].get('ocr_text')]
print('figures changed v1->v2',len(ch))
random.seed(20261208)
for i in random.sample(ch,10):
    x=v1[i]['ocr_text'] or '';y=v2[i]['ocr_text'] or ''
    wx=collections.Counter(re.findall(r'\w+',re.sub(r'<\|.*?\|>','',x).lower()));wy=collections.Counter(re.findall(r'\w+',y.lower()))
    print(i,len(x),len(y),'distinct words lost:',sorted(set(wx)-set(wy))[:25])
