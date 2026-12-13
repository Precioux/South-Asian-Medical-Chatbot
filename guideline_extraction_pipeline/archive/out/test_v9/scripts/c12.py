import json,collections,os,re
from transformers import AutoTokenizer
tk=AutoTokenizer.from_pretrained(os.environ['BGE_M3_DIR']); N=lambda s:len(tk(s,add_special_tokens=False)['input_ids'])
T={json.loads(l)['region_id']:json.loads(l) for l in open('out/tables_v8.jsonl')}
C=[json.loads(l) for l in open('out/chunks_v7_256.jsonl')]
by=collections.defaultdict(list)
for c in C:
    if c['type']=='table' and c.get('parts') and c['parts']['of']>1: by[c['table_id']].append(c)
cuts=[];empty=[];orphan=[]
def rowtext(t,g):
    cols=['']*t['n_cols']
    for c in t['cells']:
        if c['row']<=g<c['row']+c['row_span']:
            cols[c['col']]=c['text']
    return '| '+' | '.join(cols)+' |'
for tid,cs in by.items():
    t=T[tid]; n=t['n_rows']; h=t['header_rows']
    cs.sort(key=lambda c:c['parts']['part'])
    P=list(range(n))
    def f(a):
        while P[a]!=a: P[a]=P[P[a]]; a=P[a]
        return a
    def u(a,b): P[f(a)]=f(b)
    starts=collections.defaultdict(list)
    for c in t['cells']: starts[c['row']].append(c)
    for c in t['cells']:
        for r in range(c['row'],min(n-1,c['row']+c['row_span']-1)): u(r,r+1)
    label=set()
    for r in range(h,n):
        s=starts[r]
        if len(s)==1 and s[0]['col_span']>=max(2,t['n_cols']//2) and s[0]['row_span']==1 :
            label.add(r)
    for r in label:
        if r+1<n: u(r,r+1)
    # group tokens
    rt=[N(rowtext(t,g)) for g in range(n)]
    groups=collections.defaultdict(list)
    for r in range(h,n): groups[f(r)].append(r)
    # parts: grid rows
    for a,b in zip(cs,cs[1:]):
        if a['parts']['rows'] is None or b['parts']['rows'] is None: cuts.append((tid,'rows None',a['chunk_id'],b['chunk_id'])); continue
        e=a['parts']['rows'][1]+h; s2=b['parts']['rows'][0]+h
        if s2!=e+1: cuts.append((tid,'GAP rows',a['chunk_id'],e,s2)); continue
        # cut between e and s2
        lab_end = e in label
        same=f(e)==f(s2)
        if lab_end: orphan.append((tid,t['page'],a['chunk_id'],e,t['cells'] and next(c['text'][:40] for c in starts[e])))
        if same:
            grp=groups[f(e)]
            body=sum(rt[g] for g in grp)
            # overhead = chunk tokens minus its own row tokens, min of the two
            def over(c):
                rr=range(c['parts']['rows'][0]+h,c['parts']['rows'][1]+h+1)
                return c['tokens']-sum(rt[g] for g in rr)
            ov=min(over(a),over(b))
            # does b repeat the label rows above the group?
            lab_rep=[g for g in grp if g in label and N(starts[g][0]['text'][:30]) and starts[g][0]['text'][:30] in b['text'].split('\n\n',1)[-1][:2500]]
            cuts.append(dict(table=tid,page=t['page'],part=f"{a['parts']['part']}->{b['parts']['part']}",cut_after_grid_row=e,group=(grp[0],grp[-1]),group_rows=len(grp),group_tokens=body,overhead=ov,total=body+ov,justified=body+ov>384,label_row_last_in_part=lab_end))
    # empty / label-only parts
    for c in cs:
        rr=range(c['parts']['rows'][0]+h,c['parts']['rows'][1]+h+1) if c['parts']['rows'] else []
        if rr and all((g in label) for g in rr): empty.append((tid,c['chunk_id'],'only label rows'))
        if not rr: empty.append((tid,c['chunk_id'],'no rows (footnote only?)',c['tokens']))
print('tables split',len(by),'boundaries',sum(len(v)-1 for v in by.values()))
ins=[c for c in cuts if isinstance(c,dict)]
print('cuts inside a group',len(ins),'unjustified',sum(1 for c in ins if not c['justified']))
for c in ins: print(c)
print('other cut records',[c for c in cuts if not isinstance(c,dict)])
print('label row is last row of a part (any):',len(orphan)); 
for o in orphan: print(o)
print('empty/label-only parts',empty)
# any chunk whose body is only header
for c in C:
    if c['type']=='table':
        body=[l for l in c['text'].split('\n') if l.startswith('|')]
        if len(body)<=2 and not c.get('show_image_only'): print('NO BODY ROWS',c['chunk_id'],c['tokens'],repr(c['text'][:150]))
