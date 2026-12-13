import json,collections,os,re
T={json.loads(l)['region_id']:json.loads(l) for l in open('out/tables_v8.jsonl')}
C=[json.loads(l) for l in open('out/chunks_v6_256.jsonl')]
by=collections.defaultdict(list)
for c in C:
    if c['type']=='table' and c.get('parts') and c['parts']['of']>1: by[c['table_id']].append(c)
def norm(s): return re.sub(r'\s+',' ',s).strip()
tot=0; A=[];B=[];anom=[]
for tid,cs in sorted(by.items()):
    t=T[tid]; n=t['n_rows']; h=t['header_rows']; cs.sort(key=lambda c:c['parts']['part'])
    starts=collections.defaultdict(list)
    for c in t['cells']: starts[c['row']].append(c)
    # label rows: only one starting cell, in col 0, with text
    lab={r for r in range(h,n) if len(starts[r])==1 and starts[r][0]['col']==0 and norm(starts[r][0]['text']) and t['n_cols']>=2 and starts[r][0]['row_span']==1}
    # also title-bar style rows (one cell spanning >=2 cols) covered above if col0
    def body(c): return norm(c['text'].split('\n\n',1)[-1] if c['text'].count('\n\n') else c['text'])
    for a,b in zip(cs,cs[1:]):
        tot+=1
        if not a['parts']['rows'] or not b['parts']['rows']: anom.append((tid,a['chunk_id'],b['chunk_id'],'no rows')); continue
        e=a['parts']['rows'][1]+h; s2=b['parts']['rows'][0]+h
        if s2!=e+1: anom.append((tid,a['chunk_id'],b['chunk_id'],'gap/overlap',e,s2)); continue
        # A: any cell crossing the cut (row-span component)
        cross=[c for c in t['cells'] if c['row']<=e<c['row']+c['row_span']-1]
        bt=norm(b['text']); at=norm(a['text'])
        if cross:
            # does b show the crossing cells' text? (spanned cells are repeated in markdown)
            rep=all(norm(c['text'])=='' or norm(c['text']) in bt for c in cross)
            A.append((tid,t['page'],a['chunk_id'],b['chunk_id'],e,[(c['row'],c['col'],c['row_span'],c['text'][:25]) for c in cross][:3],'crossing text repeated in next part' if rep else 'NOT repeated'))
        # B: label above cut in previous part, next part's first row is not a label
        Ls=[r for r in sorted(lab) if r<=e]
        if s2 not in lab and Ls:
            # label stack: last label row; and the previous label row if first rows between are non-label (sub-heading under heading)
            L=Ls[-1]
            stack=[L]
            # walk back over consecutive earlier labels separated only by non-label rows? take previous label too
            if len(Ls)>=2: stack.append(Ls[-2])
            info=[]
            for r in stack:
                tx=norm(starts[r][0]['text']); info.append((r,tx[:45],tx in bt))
            # tokens not available here; group = rows from L to next label row
            nxt=min([r for r in lab if r>L],default=n)
            B.append((tid,t['page'],a['chunk_id'],b['chunk_id'],'cut after',e,'next part starts row',s2,'last label',info[0],'prev label',info[1] if len(info)>1 else None,'group rows',(L,nxt-1),'cut inside group' if s2<nxt else 'cut at group end'))
print('tables split',len(by),'boundaries',tot)
print('anomalies',anom)
print('A cuts crossing a row-span cell:',len(A))
for x in A: print(' ',x)
bi=[x for x in B if x[-1]=='cut inside group']
print('B cuts where next part starts mid-group (label above in previous part):',len(bi),' (cuts at group end:',len(B)-len(bi),')')
for x in bi: print(' ',x)
print('--- of these, label NOT repeated in next part:')
for x in bi:
    if not x[9][2]: print(' ',x)
