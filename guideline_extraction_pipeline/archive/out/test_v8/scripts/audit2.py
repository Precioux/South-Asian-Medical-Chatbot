import json,collections,re
T={json.loads(l)['region_id']:json.loads(l) for l in open('out/tables_v8.jsonl')}
C=[json.loads(l) for l in open('out/chunks_v6_256.jsonl')]
by=collections.defaultdict(list)
for c in C:
    if c['type']=='table' and c.get('parts') and c['parts']['of']>1: by[c['table_id']].append(c)
def rows(c):
    L=[l for l in c['text'].split('\n') if l.startswith('|')]
    return L[2:]  # drop header + separator
def rl(l): return l.strip('| ').split(' |')[0][:38]
for tid,cs in sorted(by.items()):
    cs.sort(key=lambda c:c['parts']['part']); t=T[tid]; h=t['header_rows']
    for a,b in zip(cs,cs[1:]):
        if not a['parts']['rows'] or not b['parts']['rows']: continue
        e=a['parts']['rows'][1]+h; s2=b['parts']['rows'][0]+h; k=s2-h  # grid row index of first new row
        rb=rows(b); ra=rows(a)
        # number of repeated rows at top of b = len(rb)-(rows in range)
        n_new=b['parts']['rows'][1]-b['parts']['rows'][0]+1
        rep=rb[:len(rb)-n_new]; new=rb[len(rb)-n_new:]
        print(tid,a['chunk_id'][-4:],'->',b['chunk_id'][-4:],'| a ends:',rl(ra[-1]),'| b repeated:',[rl(x) for x in rep],'| b new starts:',[rl(x) for x in new[:2]])
