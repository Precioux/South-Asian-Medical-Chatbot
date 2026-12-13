"""C14: own grid reconstruction from map cells + own markdown parser; no builder code used."""
import json,re,collections,sys
load=lambda p:[json.loads(l) for l in open(p,encoding='utf-8')]
M={r['region_id']:r for r in load('out/map_filled_v8.jsonl')}
C=load('out/chunks_v7_256.jsonl'); PREV={c['chunk_id']:c for c in load('out/chunks_v6_256.jsonl')}
T8={t['region_id']:t for t in load('out/tables_v8.jsonl')}
nz=lambda s:re.sub(r'\s+',' ',s or '').strip()
NOTE=re.compile(r' ?\(merged: ([^()]*(?:\([^()]*\)[^()]*)*)\)$')
def grid(t):
    g={}
    prob=[]
    for c in t['cells']:
        for i in range(c['row'],c['row']+c['row_span']):
            for j in range(c['col'],c['col']+c['col_span']):
                if (i,j) in g: prob.append(('overlap',t['region_id'],i,j))
                if i>=t['n_rows'] or j>=t['n_cols']: prob.append(('outside',t['region_id'],i,j))
                g[(i,j)]=c
    for i in range(t['n_rows']):
        for j in range(t['n_cols']):
            if (i,j) not in g: prob.append(('uncovered',t['region_id'],i,j))
    return g,prob
def mdcells(line):
    assert line.startswith('|') and line.endswith('|'),line
    parts=re.split(r'(?<!\\)\|',line)[1:-1]
    return [p.strip().replace('\\|','|') for p in parts]
def unbold(s):
    m=re.match(r'^\*\*(.*)\*\*$',s); return m.group(1) if m else s
E=collections.defaultdict(list); stats=collections.Counter(); probs=[]
for t in M.values():
    if t['type']=='table' and not t['excluded']:
        probs+=grid(t)[1]
        a=T8[t['region_id']]
        if [(c['row'],c['col'],c['row_span'],c['col_span'],c['text']) for c in a['cells']]!=[(c['row'],c['col'],c['row_span'],c['col_span'],c['text']) for c in t['cells']]: E['map vs tables_v8 cells differ'].append(t['region_id'])
bytab=collections.defaultdict(list)
for c in C:
    if c['type']=='table' and not c['show_image_only']: bytab[c['table_id']].append(c)
for tid,cs in bytab.items():
    t=M[tid]; g,_=grid(t); nc=t['n_cols']
    cs.sort(key=lambda c:c['parts']['part'])
    hf=t.get('header_from')
    if t['header_rows']>0: src=t; hr=t['header_rows']; off=hr
    elif hf: src=M[hf['region_id']]; hr=hf['header_rows']; off=0
    else: src=t; hr=0; off=0
    sg,_=grid(src)
    if src['n_cols']!=nc: E['header_from has another column count'].append((tid,nc,src['region_id'],src['n_cols']))
    titlerows=[i for i in range(hr) if hr>1 and len([c for c in src['cells'] if c['row']==i and nz(c['text'])])==1 and [c for c in src['cells'] if c['row']==i and nz(c['text'])][0]['col_span']==src['n_cols']]
    hrows=[i for i in range(hr) if i not in titlerows]
    def row(G,i,w): return [(nz(G[(i,j)]['text']) if (i,j) in G else '') for j in range(w)]
    exp_head=[(row(sg,i,src['n_cols'])+['']*nc)[:nc] for i in hrows] or [['']*nc]
    body={i:row(g,i,nc) for i in range(off,t['n_rows'])}
    covered_rows=collections.Counter()
    for c in cs:
        stats['chunks']+=1
        lines=c['text'].split('\n')
        tl=[l for l in lines if l.startswith('|')]
        notes_seen=collections.defaultdict(list); shown_merged=set()
        if not tl:
            E['chunk without markdown rows'].append((c['chunk_id'],tid,c['parts'])); continue
        parsed=[]
        for l in tl:
            cells=mdcells(l)
            if all(x=='---' for x in cells): parsed.append(('sep',cells,None)); continue
            vals=[];nts=[]
            for x in cells:
                bold=x.startswith('**') and x.endswith('**') and len(x)>4
                y=unbold(x); m=NOTE.search(y)
                nts.append(m.group(1) if m else None)
                vals.append(nz(NOTE.sub('',y)))
            parsed.append(('row',vals,nts))
        sep=[k for k,p in enumerate(parsed) if p[0]=='sep']
        has_head = sep==[1]
        if not has_head:
            E['no header/separator'].append((c['chunk_id'],sep)); continue
        head=[parsed[0]]+parsed[2:2+len(hrows)-1] if hrows else [parsed[0]]
        rest=parsed[2+max(len(hrows)-1,0):]
        for k,(p,exp) in enumerate(zip(head,exp_head)):
            stats['header rows checked']+=1
            if len(p[1])!=nc: E['column count'].append((c['chunk_id'],'header',len(p[1]),nc))
            if [nz(x) for x in p[1]]!=exp:
                E['header row differs'].append((c['chunk_id'],tid,'src',src['region_id'],k,p[1],exp))
        def mark(G,srcT,i,vals,nts,where):
            for j,(v,n) in enumerate(zip(vals,nts)):
                cell=G.get((i,j))
                stats['positions']+=1
                if cell is None or not nz(cell['text']):
                    if v: E['text in a position no text cell covers'].append((c['chunk_id'],where,i,j,v[:60]))
                    if n: E['note on empty position'].append((c['chunk_id'],i,j,n))
                    continue
                merged=cell['row_span']>1 or cell['col_span']>1
                if merged:
                    stats['merged positions']+=1
                    key=(srcT['region_id'],cell['row'],cell['col']); shown_merged.add(key)
                    if not v: E['EMPTY covered position'].append((c['chunk_id'],where,i,j,nz(cell['text'])[:60]))
                    if n: notes_seen[key].append((n,cell,srcT))
                elif n: E['note on unmerged cell'].append((c['chunk_id'],i,j,n))
        for k,(p,i) in enumerate(zip(head,hrows)): mark(sg,src,i,p[1],p[2],'header')
        # body rows
        pr=c['parts']['rows']
        ids=list(range(pr[0]+off,pr[1]+off+1)) if pr else []
        # parts.rows index = grid row - off
        n_lab=len(rest)-len(ids)
        if n_lab<0: E['fewer body rows than parts.rows'].append((c['chunk_id'],len(rest),ids)); continue
        labels=rest[:n_lab]; main=rest[n_lab:]
        for p,i in zip(main,ids):
            stats['body rows checked']+=1; covered_rows[i]+=1
            if len(p[1])!=nc: E['column count'].append((c['chunk_id'],i,len(p[1]),nc))
            if p[1]!=body[i]: E['body row differs'].append((c['chunk_id'],tid,i,p[1],body[i]))
            mark(g,t,i,p[1],p[2],'body')
        for p in labels:
            stats['repeated label rows']+=1
            m=[i for i in body if body[i]==p[1] and (not ids or i<ids[0])]
            if not m: E['repeated row not found above'].append((c['chunk_id'],p[1])); continue
            mark(g,t,m[-1],p[1],p[2],'label')
        # title rows shown as bold line
        for i in titlerows:
            x=nz([c_ for c_ in src['cells'] if c_['row']==i and nz(c_['text'])][0]['text'])
            if '**'+x+'**' not in c['text']: E['title row missing'].append((c['chunk_id'],x))
        for key in shown_merged:
            stats['merged cells shown']+=1
            cell=next(x for x in M[key[0]]['cells'] if (x['row'],x['col'])==key[1:])
            if not notes_seen[key]: E['merged cell without note'].append((c['chunk_id'],key,cell['row_span'],cell['col_span'],nz(cell['text'])[:50]))
            elif len(notes_seen[key])>1: E['note more than once'].append((c['chunk_id'],key,len(notes_seen[key])))
            for n,cell,sT in notes_seen[key]:
                rs,cl=cell['row_span'],cell['col_span']
                a=re.search(r'same for (\d+) rows',n)
                if (rs>1)!=bool(a) or (a and int(a.group(1))!=rs): E['note: wrong row count'].append((c['chunk_id'],key,rs,n))
                if cl>1:
                    ok=('applies to all columns' in n and cl>=sT['n_cols']) or (cl<sT['n_cols'] and (re.search(r'same for %d columns'%cl,n) or (cl==2 and 'same for both columns' in n)))
                    if not ok: E['note: wrong column wording'].append((c['chunk_id'],key,cl,sT['n_cols'],n))
                    q=re.findall(r'"([^"]*)"',n)
                    if q:
                        names=[]
                        for j in range(cell['col'],cell['col']+cl):
                            nm=[]
                            for i in hrows:
                                x=sg.get((i,j)) if sT is not src else sg.get((i,j))
                                if x and nz(x['text']) and nz(x['text']) not in nm: nm.append(nz(x['text']))
                            names.append(' / '.join(nm))
                        if q!=list(dict.fromkeys(names)): E['note: column names differ'].append((c['chunk_id'],key,q,names))
                elif 'column' in n: E['note: column wording on 1 col'].append((c['chunk_id'],key,n))
        # text outside the table vs v5, and compact embed text
        o=PREV[c['chunk_id']]
        non=lambda s:[l for l in s.split('\n') if l.strip() and not l.startswith('|')]
        a,b=non(o['text']),non(c['text'])
        if a!=b:
            added=list((collections.Counter(b)-collections.Counter(a)).elements()); removed=list((collections.Counter(a)-collections.Counter(b)).elements())
            if not (c['parts'].get('caption_from') and all(x.endswith(' (continued)') for x in added)): E['non-table lines differ from v5'].append((c['chunk_id'],'removed',removed,'added',added))
            else: stats['continued caption added']+=1
            if removed: E['v5 non-table line removed'].append((c['chunk_id'],removed,added))
        head_,compact=c['embed_text'].split('\n',1)
        ot=[l for l in o['embed_text'].split('\n')[1:] if l.startswith('|')]; ct=[l for l in compact.split('\n') if l.startswith('|')]
        if ot!=ct: E['embed_text table rows differ from v5'].append(c['chunk_id'])
        if '(merged:' in c['embed_text']: E['merged note in embed_text'].append(c['chunk_id'])
    miss=[i for i in body if covered_rows[i]==0]; dup=[i for i,v in covered_rows.items() if v>1]
    if miss: E['body row in no part'].append((tid,miss,[nz(' | '.join(body[i]))[:80] for i in miss]))
    if dup: E['body row in two parts'].append((tid,dup))
print('grid problems',probs[:20],len(probs))
print(dict(stats))
for k,v in E.items():
    print('==',k,len(v))
    for x in v[:int(sys.argv[1]) if len(sys.argv)>1 else 40]: print('  ',x)
