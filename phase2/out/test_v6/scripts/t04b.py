import pymupdf,json,re,collections
doc=pymupdf.open('../data/source.pdf')
R=[json.loads(l) for l in open('out/map_filled_v6.jsonl')]
bypage=collections.defaultdict(list)
for r in R:
    bypage[r['page']].append(' '.join([r['text'] or '']+[c['text'] for c in (r.get('cells') or [])]))
miss=[];tot=0; caret_total=0
for p,v in bypage.items():
    caret_total+=sum(s.count('^') for s in v)
for pn in range(len(doc)):
    p=pn+1
    if p in range(4,9): continue
    page=doc[pn]; big=re.sub(r'\s','',' '.join(bypage[p]))
    for b in page.get_text('rawdict')['blocks']:
        for l in b.get('lines',[]):
            maxsz=max(s['size'] for s in l['spans'])
            for s in l['spans']:
                sup=(s['flags']&1) or (s['size']<0.85*maxsz and s['origin'][1]<l['spans'][0]['origin'][1]-1.5 and any(t['size']>=0.85*maxsz for t in l['spans']))
                if not sup: continue
                t=''.join(c['c'] for c in s['chars']).strip()
                if not t or not any(ch.isalnum() or ch in '+-−*#†' for ch in t): continue
                tot+=1
                if '^'+re.sub(r'\s','',t) not in big and not ('^'+t[0] in big): miss.append((p,t))
print('superscript spans',tot,'without ^ in map',len(miss),'^ in map',caret_total)
print(miss[:40])
# power-of-ten without caret: "10[0-9]" patterns after x/× in cells/text
bad=[]
for r in R:
    for s in [r['text'] or '']+[c['text'] for c in (r.get('cells') or [])]+[w['text'] for w in ((r.get('words_inside') or {}).get('words',[]) if isinstance(r.get('words_inside'),dict) else [])]:
        for m in re.finditer(r'(?:×|x|X)\s?10\d+(?:/|\b)',s):
            bad.append((r['page'],r['region_id'],m.group(0)))
print('unmarked power-of-ten',bad)
