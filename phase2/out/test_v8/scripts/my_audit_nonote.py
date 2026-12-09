import json,collections,re
T={json.loads(l)['region_id']:json.loads(l) for l in open('out/tables_v8.jsonl')}
C=[json.loads(l) for l in open('out/chunks_v6_256.jsonl')]
by=collections.defaultdict(list)
for c in C:
    if c['type']=='table' and c.get('parts') and c['parts']['of']>1: by[c['table_id']].append(c)
n_=lambda s:re.sub(r'\s+',' ',s).strip()
def lines(c): return [n_(re.sub(r' \(merged: [^)]*\)','',l)) for l in c['text'].split('\n') if l.startswith('|')]
bad=[];tot=0;rep=0;dups=[]
for tid,cs in sorted(by.items()):
    t=T[tid];h=t['header_rows'];N=t['n_rows'];cs.sort(key=lambda c:c['parts']['part'])
    st=collections.defaultdict(list)
    for c in t['cells']: st[c['row']].append(c)
    def head(r):
        ne=[c for c in st[r] if n_(c['text'])]
        return len(ne)==1 and ne[0]['col']==0 and N>h+1
    H=[r for r in range(h,N) if head(r)]
    for a,b in zip(cs,cs[1:]):
        tot+=1
        if not a['parts']['rows'] or not b['parts']['rows']: print('SKIP no rows',tid,b['chunk_id']); continue
        e=a['parts']['rows'][1]+h; s2=b['parts']['rows'][0]+h
        bl=lines(b); al=lines(a)
        # repeated heading lines in b = lines of b equal to an earlier-row heading
        # (1) crossing cells text visible in b
        for c in t['cells']:
            if c['row']<=e<c['row']+c['row_span']-1 and n_(c['text']) and n_(c['text']) not in ' '.join(bl): bad.append((tid,b['chunk_id'],'crossing cell text missing',c['text'][:40]))
        # (2) heading rows above the cut, since the previous... all headings r<=e whose group still open at s2:
        # open group: heading r (<=e) with no other heading between r and s2 -> must be shown; also the heading before it if it's nested (a heading row followed directly...)
        if s2 in H: continue
        L=[r for r in H if r<=e]
        if not L: continue
        r=L[-1]; rowtxt=n_(st[r][0]['text'])
        # row r printed in markdown: any line in b beginning with '| '+text
        ok=any(l.startswith('| '+rowtxt[:30]) for l in bl)
        if ok: rep+=1
        else: bad.append((tid,b['chunk_id'],'heading row above cut not shown',r,rowtxt[:50],'b starts',bl[2:4] if len(bl)>3 else bl))
        # identical to printed row: the repeated line must equal the line in a (or in the original part) 
        if ok:
            line=[l for l in bl if l.startswith('| '+rowtxt[:30])][0]
            srcs=[l for x in cs for l in lines(x) if l.startswith('| '+rowtxt[:30])]
            if any(s!=line for s in srcs if s.split('|')[1]==line.split('|')[1]): dups.append((tid,b['chunk_id'],line[:80],[s[:80] for s in srcs]))
        # duplicate rows inside b
        from collections import Counter
        d=[k for k,v in Counter(bl[2:]).items() if v>1]
        if d: dups.append((tid,b['chunk_id'],'duplicate line in part',d[0][:80]))
print('boundaries',tot,'next part starts with data under an open heading:',rep+sum(1 for x in bad if x[2].startswith('heading')),'shown',rep)
for x in bad: print('BAD',x)
for x in dups: print('DUP',x)
print('---- exact-identity of repeated heading rows')
nbad=0;nchk=0
for tid,cs in sorted(by.items()):
    t=T[tid];h=t['header_rows'];N=t['n_rows'];cs.sort(key=lambda c:c['parts']['part'])
    st=collections.defaultdict(list)
    for c in t['cells']: st[c['row']].append(c)
    H=[r for r in range(h,N) if len([c for c in st[r] if n_(c['text'])])==1 and [c for c in st[r] if n_(c['text'])][0]['col']==0 and N>h+1]
    for i,b in enumerate(cs[1:],1):
        if not b['parts']['rows']: continue
        s2=b['parts']['rows'][0]+h
        if s2 in H: continue
        L=[r for r in H if r<s2]
        if not L: continue
        r=L[-1]; px='| '+n_(st[r][0]['text'])[:30]
        bl=lines(b)
        # real position: rows of b are [s2..]; repeated line is the one at top before row s2 content
        rl=[l for l in bl[2:] if l.startswith(px)]
        # source: last line with prefix in parts < i, taken from the part that really holds row r
        holder=[x for x in cs[:i] if x['parts']['rows'] and x['parts']['rows'][0]+h<=r<=x['parts']['rows'][1]+h]
        if not holder: print('no holder',tid,r); continue
        src=[l for l in lines(holder[0])[2:] if l.startswith(px)]
        nchk+=1
        # the real row is the one at position r - start; use occurrence index
        k=sum(1 for q in range(holder[0]['parts']['rows'][0]+h,r) if n_(' '.join(c['text'] for c in st[q][:1]))[:30]==n_(st[r][0]['text'])[:30])
        s=src[-1] if src else None
        # repeated line is first line after header in b
        first=next((l for l in bl[2:6] if l.startswith(px)),'ABSENT')
        if first!=s: nbad+=1; print('MISMATCH',tid,b['chunk_id'],'first line of b:',first[:90],'| printed row r',r,':',(s or '')[:90])
print('checked',nchk,'mismatches',nbad)
