"""C12 audit of out/chunks_v5_256.jsonl: every cut between two parts of a table that falls inside a row group (rows tied by a row span, or a label row with the rows under it);
for each: group tokens (cell texts) + header tokens, 'justified' if > 384, and whether the group label / header are repeated at the top of the next part. Also: chunks holding only label / header rows.
usage: audit_groups.py [chunks] [map] -> chunk_v5_work/audit_groups.md (+ .json)   (senv, USE_TF=0, BGE_M3_DIR)"""
import sys,os,json,re,collections
os.environ.setdefault('USE_TF','0'); os.environ.pop('HF_TOKEN',None)
from transformers import AutoTokenizer
TOK=AutoTokenizer.from_pretrained(os.environ['BGE_M3_DIR']); nt=lambda s:len(TOK(s,add_special_tokens=False)['input_ids']) if s else 0
CH=sys.argv[1] if len(sys.argv)>1 else 'out/chunks_v5_256.jsonl'; MP=sys.argv[2] if len(sys.argv)>2 else 'out/map_filled_v7.jsonl'
OUTP=sys.argv[3] if len(sys.argv)>3 else 'out/chunk_v5_work'
C=[json.loads(l) for l in open(CH)]; T={}
for l in open(MP):
    r=json.loads(l)
    if r['type']=='table': T[r['region_id']]=r
nz=lambda s:re.sub(r'\s+',' ',s or '').strip()
by=collections.defaultdict(list)
for c in C:
    if c['type']=='table' and c.get('parts') and c['parts']['of']>1: by[c['table_id']].append(c)
rows_out=[];viol=[];empty=[];subhead_lost=[]
for tid,cs in sorted(by.items()):
    t=T[tid]; cs.sort(key=lambda c:c['parts']['part']); off=t['header_rows'] if (t['header_rows']>0 and not t.get('header_from')) else 0
    nrows=t['n_rows']-off
    cellsby=collections.defaultdict(list)
    for c in t['cells']:
        for r in range(c['row'],c['row']+c['row_span']): cellsby[r-off].append(c)
    rowtxt=lambda k:' '.join(nz(c['text']) for c in sorted(cellsby[k],key=lambda c:c['col']) if c['row']==k+off)
    def rowmd(k):
        cells=[]
        for col in range(t['n_cols']):
            cc=[c for c in cellsby[k] if c['col']<=col<c['col']+c['col_span']]
            cells.append(nz(cc[0]['text']) if cc and (cc[0]['col']==col) else '')
        return '| '+' | '.join(cells)+' |'
    rowtok={k:nt(rowmd(k)) for k in range(nrows)}
    lab=[False]*nrows
    for k in range(nrows):
        cov=[c for c in cellsby[k] if nz(c['text'])]
        if t['n_cols']>1 and len(cov)==1 and cov[0]['col']==0 and cov[0]['row_span']==1: lab[k]=True
    labshort={k for k in range(nrows) if lab[k] and nt(rowtxt(k))<=25}
    groups=[]; iv=sorted((max(c['row']-off,0),min(c['row']-off+c['row_span']-1,nrows-1)) for c in t['cells'] if c['row_span']>1)
    mer=[]
    for a_,b_ in iv:       # transitive components of overlapping row spans
        if mer and a_<=mer[-1][1]: mer[-1][1]=max(mer[-1][1],b_)
        else: mer.append([a_,b_])
    for a_,b_ in mer: groups.append(('span',a_,b_))
    cur=None
    for k in range(nrows):
        if lab[k]:
            if cur is not None: groups.append(('label',cur,k-1))
            cur=k
    if cur is not None: groups.append(('label',cur,nrows-1))
    head=nt(cs[0]['text'].split('\n\n')[0]) if False else 0
    for i in range(len(cs)-1):
        a=cs[i]['parts']['rows']; b=cs[i+1]['parts']['rows']
        if not a or not b: continue
        e=a[1]
        for kind,g0,g1 in groups:
            if g0<=e<g1 and g1>=b[0] and g0<=a[1]:
                # cut between e and e+1 inside the group
                size=sum(rowtok[k] for k in range(g0,g1+1)); tl=cs[i+1]['text'].split('\n'); si=[q for q,l in enumerate(tl) if l.startswith('| ---')][0]
                h=nt('\n'.join(tl[:si+1])); lk=[k for k in range(g0+1) if lab[k]]
                if lk and lk[-1]<g0: h+=rowtok[lk[-1]]+2*t['n_cols']
                nxt=cs[i+1]['text']; lab_ok=None
                if kind=='label' or lab[g0]: lab_ok=nz(rowtxt(g0))[:30] in nz(nxt)
                this=cs[i]['text']; extra=[l for l in cs[i+1]['text'].split('\n') if l not in set(this.split('\n'))]
                comb=nt(this+'\n'+'\n'.join(extra))      # exact: the two parts merged (header and label once)
                viol.append(dict(table=tid,page=t['page'],kind=kind,group_rows=[g0,g1],group_tokens=size,merged_tokens=comb,justified=(size+h>384) or comb>384,cut_after_row=e,label_repeated_in_next=lab_ok,chunks=[cs[i]['chunk_id'],cs[i+1]['chunk_id']]))
    for i in range(len(cs)-1):       # sub-heading (text in col 0, nothing in col 1) above the first row of the next part must be shown in it
        b_=cs[i+1]['parts']['rows']
        if not b_: continue
        k0=b_[0]
        def sh(k):
            r=[nz(next((c['text'] for c in cellsby[k] if c['col']==col),'')) for col in range(t['n_cols'])]
            return bool(r[0]) and not r[1] and t['n_cols']>=3
        if sh(k0) or lab[k0]: continue
        for j in range(k0-1,-1,-1):
            if lab[j]: break
            if sh(j):
                if nz(rowtxt(j))[:30] not in nz(cs[i+1]['text']): subhead_lost.append((tid,cs[i]['chunk_id'],cs[i+1]['chunk_id'],nz(rowtxt(j))[:40]))
                break
    for c in cs:
        lines=[l for l in c['text'].split('\n') if l.startswith('|') and not l.startswith('| ---')]
        data=[l for l in lines[1:] if any(x.strip() for x in l.strip('|').split('|'))]
        rr=c['parts']['rows']
        if rr:
            ks=range(rr[0],rr[1]+1)
            if all(k in labshort for k in ks): empty.append((c['chunk_id'],'only label rows'))
        if not data and not (c['parts']['rows'] is None and c['text'].strip() and '|' not in c['text']): empty.append((c['chunk_id'],'no row below the header'))
# all chunks (also whole tables): table chunk with no data row
for c in C:
    if c['type']=='table' and not c.get('show_image_only'):
        lines=[l for l in c['text'].split('\n') if l.startswith('|') and not l.startswith('| ---')]
        if len(lines)<2 and not (c['parts'] and c['parts']['rows'] is None and c['parts']['part']>1 and c['text'].strip()): empty.append((c['chunk_id'],'header only (all chunks scan)'))
    if c['type']=='text' and len(c['text'].strip())==0: empty.append((c['chunk_id'],'empty text'))
res=dict(subhead_not_repeated=subhead_lost,violations=viol,not_justified=[v for v in viol if not v['justified']],label_not_repeated=[v for v in viol if v['justified'] and v['label_repeated_in_next'] is False],empty=sorted(set(empty)))
json.dump(res,open(f'{OUTP}/audit_groups.json','w'),indent=1)
o=['# C12 audit: cuts inside row groups','',f"{len(viol)} cuts inside a group, {len(res['not_justified'])} not justified (group + header <= 384), {len(res['label_not_repeated'])} justified without the label repeated, {len(res['empty'])} label/header-only chunks",'','| table | page | kind | group rows | group tokens | justified | label repeated | cut after row | chunks |','|---|---|---|---|---|---|---|---|---|']
for v in viol: o.append(f"| {v['table']} | {v['page']} | {v['kind']} | {v['group_rows']} | {v['group_tokens']} | {v['justified']} | {v['label_repeated_in_next']} | {v['cut_after_row']} | {', '.join(v['chunks'])} |")
o+=['','Sub-heading above the first row of a part but not in it: '+str(len(subhead_lost))+' '+str(subhead_lost),'Label/header-only chunks: '+str(res['empty'])]
open(f'{OUTP}/audit_groups.md','w').write('\n'.join(o)); print('\n'.join(o[:4]));print(res['empty'])
