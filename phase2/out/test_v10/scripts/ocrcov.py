import json,csv,re,collections,unicodedata,os
L=lambda p:[json.loads(l) for l in open(p,encoding='utf-8')]
C=L('out/chunks_v8_256.jsonl');M=L('out/map_filled_v8.jsonl');R={r['region_id']:r for r in M}
def toks(s): return re.findall(r'[a-z0-9]+',unicodedata.normalize('NFKC',s or '').lower().replace('’',''))
txt=collections.defaultdict(list); boxes=collections.defaultdict(list)
for c in C:
    for p in c['pdf_pages']: txt[p].append(c['text'])
    if c.get('image_path'):
        ids=[c['figure_id']] if c['type']=='figure' else [c['table_id']]
        for i in ids:
            r=R[i]; boxes[r['page']].append((r['l']-4,r['t']-4,r['r']+4,r['b']+4))
excluded_pages=set(range(1,9))|{9,10,16,284}
out=[]
for p in range(11,475):
    f=f'out/test_v10/ocr/p{p:04d}.tsv'
    if p in excluded_pages or not os.path.exists(f): continue
    lines=collections.defaultdict(list)
    for row in csv.DictReader(open(f),delimiter='\t',quoting=csv.QUOTE_NONE):
        if row['level']=='5' and row['text'] and float(row['conf'])>=60:
            lines[(row['block_num'],row['par_num'],row['line_num'])].append(row)
    have=''.join(toks(' '.join(t for q in (p-1,p,p+1) for t in txt[q])))
    hs=set(toks(' '.join(t for q in (p-1,p,p+1) for t in txt[q])))
    ex=[(r['l']-2,r['t']-2,r['r']+2,r['b']+2) for r in M if r['page']==p and r['excluded']]
    for k,ws in lines.items():
        x0=min(int(w['left']) for w in ws)*.36;y0=min(int(w['top']) for w in ws)*.36
        x1=max(int(w['left'])+int(w['width']) for w in ws)*.36;y1=max(int(w['top'])+int(w['height']) for w in ws)*.36
        cx,cy=(x0+x1)/2,(y0+y1)/2
        s=' '.join(w['text'] for w in ws)
        t=[x for x in toks(s) if len(x)>=3]
        if len(t)<2 and not (len(t)==1 and len(t[0])>=6): continue
        miss=[x for x in t if x not in hs and x not in have]
        if len(miss)/len(t)<0.5: continue
        inimg=any(a<=cx<=c_ and b<=cy<=d for a,b,c_,d in boxes[p])
        inex=any(a<=cx<=c_ and b<=cy<=d for a,b,c_,d in ex)
        if inimg or inex: continue
        out.append((p,round(y0),s))
print(len(out))
for o in out: print(*o)
