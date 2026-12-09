import json,collections,re
T={json.loads(l)['region_id']:json.loads(l) for l in open('out/tables_v8.jsonl')}
C=[json.loads(l) for l in open('out/chunks_v6_256.jsonl')]
by=collections.defaultdict(list)
for c in C:
    if c['type']=='table' and c.get('parts') and c['parts']['of']>1: by[c['table_id']].append(c)
n=0
for tid,cs in sorted(by.items()):
    cs.sort(key=lambda c:c['parts']['part']); t=T[tid]; h=t['header_rows']
    st=collections.defaultdict(dict)
    for c in t['cells']: st[c['row']][c['col']]=c
    def kind(r):
        s=st[r]
        if len(s)==1 and 0 in s and s[0]['text'].strip(): return 'label'
        if 1 in s and s[1]['text'].strip() and 0 in s: return 'data'
        return 'other'
    for a,b in zip(cs,cs[1:]):
        if not a['parts']['rows'] or not b['parts']['rows']: continue
        e=a['parts']['rows'][1]+h; s2=b['parts']['rows'][0]+h
        if kind(s2)!='data': continue
        # nearest label above s2 (grid)
        L=max((r for r in range(h,s2) if kind(r)=='label'),default=None)
        if L is None: continue
        if L>=a['parts']['rows'][0]+h and L<=e:   # label sits in previous part (not in b)
            tx=st[L][0]['text']
            n+=1
            # data rows adjacent: first new row text
            print(tid,t['page'],a['chunk_id'],'->',b['chunk_id'],'| label in prev part: row',L,repr(tx[:40]),'| b starts with',st[s2][0]['text'][:25],'| label shown in b:',tx[:30] in b['text'].split('|---')[0]+b['text'].split('| --- |')[-1] if False else (tx[:30] in b['text']), '| tokens a/b',a['tokens'],b['tokens'])
print(n)
