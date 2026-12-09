import json,collections
L=lambda p:[json.loads(l) for l in open(p,encoding='utf-8')]
M={r['region_id']:r for r in L('out/map_filled_v8.jsonl')}
C=L('out/chunks_v9_256.jsonl')
by=collections.defaultdict(list)
for c in C:
    if c['type']=='table': by[c['table_id']].append(c)
def head(c):
    out=[]
    for l in c['text'].split('\n'):
        if l.startswith('|') or l.startswith('See the table image'): break
        if l.strip(): out.append(l)
    return out
for tid in sorted(by,key=lambda t:(M[t]['page'],M[t]['t'])):
    cs=by[tid]; t=M[tid]
    hs=[head(c) for c in cs]
    var=[]
    for h,c in zip(hs,cs):
        if h!=hs[0]: var.append((c['chunk_id'][-4:],h))
    tl=[l for l in cs[0]['text'].split('\n') if l.startswith('|')]
    flag='NEW' if 'title_added' in cs[0]['flags'] else ''
    print(f"T{tid} p{t['page']} sec{t['section_number']} y{t['t']:.0f}-{t['b']:.0f} cf={t.get('continues_from')} n={len(cs)} {cs[0]['chunk_id']} {flag}")
    print('   TITLE:', ' // '.join(x[:260] for x in hs[0]))
    if tl: print('   row0:',tl[0][:150])
    if var: print('   OTHER PARTS:',var[:3])
