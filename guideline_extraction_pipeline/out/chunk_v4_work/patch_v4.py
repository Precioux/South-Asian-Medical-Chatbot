# applies the step-9 changes to a copy of chunk_v2.py (kept for reproducibility: out/chunk_v4_work/chunk_v4.py is the result)
p='out/chunk_v4_work/chunk_v4.py'; s=open(p).read()
def rep(a,b):
    global s
    assert s.count(a)==1,(a[:70],s.count(a)); s=s.replace(a,b)
rep('"""Step 6: chunks_v4_256.jsonl','"""Step 9: chunks_v4_256.jsonl'); rep("usage: chunk_v2.py [outdir]","usage: chunk_v4.py [outdir]")
rep("""    for c in caption_regions(o):
        if real and c not in holder: holder[c]=holder[i]
""","""    for c in caption_regions(o):
        if real and c not in holder: holder[c]=holder[i]
        elif not real and c not in holder and live[c]['page']==o['page'] and live[c]['type'] in('section_header','caption','text','list_item') and vgap(live[c],o)<=60: holder[c]=holder[i]
""")
rep("cap_text_ok={}","""def vgap(a,b): return max(a['t']-b['b'],b['t']-a['b'],0)
cap_text_ok={}""")
rep("text_regions=[r for i,r in live.items() if r['type'] in TEXTLIKE and i not in holder]","""# heading chains directly above a table / picture are the title of that object (stay with its chunk)
TITLES=collections.defaultdict(list); LIVE_ORD=sorted(live.values(),key=lambda r:(r['page'],r['order'])); POS={r['region_id']:k for k,r in enumerate(LIVE_ORD)}
for o in list(tables.values())+list(pics.values()):
    k=POS[o['region_id']]-1; chain=[]; prev=o
    while k>=0:
        r=LIVE_ORD[k]
        if not(r['page']==o['page'] and r['type']=='section_header' and r.get('parent_id') is None and r['region_id'] not in holder and r.get('section_number')==o.get('section_number') and not r.get('used_as_caption') and (prev['t']-r['b'])<=60 and prev['t']-r['b']>=-5): break
        chain.append(r['region_id']); prev=r; k-=1
    if chain:
        for c in chain: holder[c]=holder[o['region_id']]
        TITLES[holder[o['region_id']]]+=list(reversed(chain))
text_regions=[r for i,r in live.items() if r['type'] in TEXTLIKE and i not in holder]""")
rep("        out.append(nz(r['text']))\n    return out","        out.append(' '.join(w[5] for w in r['words']) if r.get('words') else nz(r['text']))\n    return out")
i0=s.index("def table_chunks(t,notes=()):"); i1=s.index("# ------------------------------------------------------------------ build all chunks"); assert 0<i0<i1
new='''def table_chunks(t,notes=()):
    cap=nz(t.get('caption_text')); sec=sec_info(t)
    g=cell_grid(t); nc=t['n_cols']; above=['**'+nz(live[x]['text'])+'**' for x in TITLES.get(t['region_id'],[])]
    if t.get('show_image_only'):
        text='\\n'.join(above+([cap] if cap else [])+['See the table image.'])
        search='; '.join(dict.fromkeys(nz(c['text']) for c in t['cells'] if nz(c['text'])))
        return [dict(text=text,search=search,rows=None,part=(1,1),header_from=None,forced=[],img=rel(t.get('table_image')))]
    titles,hrow,extra,hfrom=header_parts(t)
    off=t['header_rows'] if (t['header_rows']>0 and hfrom is None) else 0
    body=g[off:]
    head=list(above)
    if cap: head.append(cap)
    head+=['**'+x+'**' for x in titles]
    head_lines=[md_row(hrow if hrow else ['']*nc),'| '+' | '.join(['---']*nc)+' |']+[md_row(r,bold=True) for r in extra]
    body_lines=[md_row(r) for r in body]+list(notes); nrows=len(body)
    head_text='\\n'.join(head+['']+head_lines) if head else '\\n'.join(head_lines)
    ht=ntok(head_text); bt=ntoks(body_lines)
    # row groups: rows tied by a row span, or under a label row (a row whose only text is one cell in column 0) stay together
    nbl=len(body_lines); spanbind=[False]*nbl; bind=[False]*nbl; lab=[False]*nbl
    for c in t['cells']:
        if c['row_span']>1:
            for k in range(max(c['row']-off,0)+1,min(c['row']-off+c['row_span']-1,nrows-1)+1): spanbind[k]=True
    for k in range(nrows-1):
        cov=[c for c in t['cells'] if c['row']<=k+off<c['row']+c['row_span'] and nz(c['text'])]
        if nc>1 and len(cov)==1 and cov[0]['col']==0 and cov[0]['row_span']==1: lab[k]=True
    cur_label=None
    for k in range(nrows):
        if lab[k]: cur_label=k; bind[k]=spanbind[k]
        else: bind[k]=spanbind[k] or (cur_label is not None and k>cur_label)
    groups=[]
    for k in range(nbl):
        if k>0 and bind[k]: groups[-1].append(k)
        else: groups.append([k])
    parts=[]; cur=[]; ct=ht; forced=[]; lab_row=None
    def flush():
        nonlocal cur,ct,lab_row
        if cur: parts.append(dict(idx=cur,label=lab_row))
        cur=[]; ct=ht; lab_row=None
    for grp in groups:
        gt=sum(bt[k] for k in grp)
        if cur and ct+gt>MAX: flush()
        if ht+gt<=MAX or len(grp)==1: cur=cur+grp; ct+=gt; continue
        flush(); labk=grp[0] if lab[grp[0]] else None; lt=bt[labk] if labk is not None else 0
        for k in grp:
            if cur and ct+bt[k]>MAX:
                flush()
                if labk is not None: lab_row=labk; ct=ht+lt
            cur.append(k); ct+=bt[k]
        forced.append('row group split')
    flush()
    if not parts: parts=[dict(idx=[],label=None)]
    out=[]
    for pi,pp in enumerate(parts):
        idx=pp['idx']; lines=([body_lines[pp['label']]] if pp['label'] is not None else [])+[body_lines[k] for k in idx]
        text=head_text+('\\n' if lines else '')+'\\n'.join(lines)
        tk=ntok(text); fl=list(forced) if pi==0 else []
        if tk>MAX: fl.append('single table row over max' if len(idx)==1 else 'over max')
        out.append(dict(text=text,search='',rows=((idx[0],min(idx[-1],nrows-1)) if idx and idx[0]<nrows else None),part=(pi+1,len(parts)),header_from=hfrom,forced=fl,img=None,label_row=pp['label']))
    return out

'''
s=s[:i0]+new+s[i1:]
i0=s.index("        p=c['p']; rids=c['rids']"); i1=s.index("        rec.update(type='figure'"); assert 0<i0<i1
s=s[:i0]+'''        p=c['p']; rids=c['rids']; pid=p['region_id']
        real=bool(p.get('title_is_real')); cap=nz(p.get('caption_text'))
        pp=p.get('printed_page')
        generic=f"Figure in {sec_label(p)}, page {pp if pp is not None else p['page']}"
        man=MANUAL_CAPTION.get(pid)
        text_cap=man if man else (cap if (real and cap) else generic)
        titles=[nz(live[x]['text']) for x in TITLES.get(pid,[])]
        cap_ids=set(caption_regions(p)) if real else set()
        kids=sorted([live[x] for x in extra_in_holder.get(pid,[]) if live[x]['type'] in TEXTLIKE and (live[x].get('text') or '').strip() and x not in TITLES.get(pid,[]) and x not in cap_ids],key=lambda r:(r['page'],r['t'],r['l']))
        box=[p['l'],p['t'],p['r'],p['b']]
        outside=[r for r in kids if overlap_frac([r['l'],r['t'],r['r'],r['b']],box)<0.5]; inside=[r for r in kids if r not in outside]
        shown=[nz(' '.join(w[5] for w in r['words']) if r.get('words') else r['text']) for r in outside]
        lines=[x for x in titles if x!=text_cap]+[text_cap]+[x for x in shown if x and x!=text_cap]
        text='\\n'.join(lines)
        child_text=nz(p.get('text_inside')); ocr=nz(p.get('ocr_text')) if p.get('ocr_text') else ''
        have=collections.Counter(child_text.split())
        extra_in=[nz(r['text']) for r in inside if collections.Counter(nz(r['text']).split())-have]
        search_parts=[child_text]+extra_in+[ocr]
        regs=[reg_entry(live[rid],role=('caption' if live[rid].get('used_as_caption') else ('title' if rid in TITLES.get(pid,[]) else None))) for rid in rids if rid in live]
        rk=1 if (real and p.get('caption_source') in('text_layer','heading','section')) or not real else 0
'''+s[i1:]
rep("""        rec.update(type='figure',region_ids=rids,regions=regs,table_id=None,figure_id=p['region_id'],words=None,text=text,search_text=search,""","""        rec.update(type='figure',region_ids=rids,regions=regs,table_id=None,figure_id=p['region_id'],words=None,text=text,search_text='',_search_parts=search_parts,""")
rep("flags=[f\"figure_class:{p['figure_class']}\"]+([] if real else ['generic_caption'])","flags=[f\"figure_class:{p['figure_class']}\"]+([] if (real or man) else ['generic_caption'])+(['caption_transcribed_from_image'] if man else [])+(['shown_text_from_children:%d'%len(outside)] if outside else [])")
rep("regs=[reg_entry(live[rid],role=('caption' if live[rid].get('used_as_caption') else None)) for rid in rids if rid in live]\n        rk=min(","regs=[reg_entry(live[rid],role=('caption' if live[rid].get('used_as_caption') else ('title' if rid in TITLES.get(t['region_id'],[]) else None))) for rid in rids if rid in live]\n        rk=min(")
rep("FIG_PATH=lambda r:rel(r.get('image_png'))","""FIG_PATH=lambda r:rel(r.get('image_png'))
# captions printed as a separate picture (no text layer on p385), transcribed by eye from the page image
FULL_FIG1=("Figure 1. A, Normal left ventricular (LV), left atrial, and aortic (Ao) pressure tracings are shown. DFP indicates diastolic filling period; SEP, systolic ejection period. "
  "Taken from Carabello and Grossman^7 with permission. B, Pressure gradient between pulmonary capillary wedge pressure (PCW) and left ventricle (LV) is shown for patient with MS. "
  "In this figure, left ventricular end-diastolic pressure is atypically elevated, consistent with coincident mitral regurgitation. Reproduced from Carabello and Grossman^7 with permission.")
MANUAL_CAPTION={7797:FULL_FIG1,7798:FULL_FIG1,7799:FULL_FIG1}
def cap_tokens(parts,room):
    txt=' '.join(x for x in parts if x).strip()
    if ntok(txt)<=room: return txt,False
    ws=txt.split(); lo,hi=0,len(ws)
    while lo<hi:
        m=(lo+hi+1)//2
        if ntok(' '.join(ws[:m]))<=room: lo=m
        else: hi=m-1
    return ' '.join(ws[:lo]),True""")
i0=s.index("    rec['embed_text']=f\"{ch_}{path}"); i1=s.index("    del rec['_pr']"); assert 0<i0<i1
s=s[:i0]+'''    head=f"{ch_}{path}\\n{rec['text']}"
    sp=rec.pop('_search_parts',None)
    if sp is not None or rec['search_text']:
        parts=sp if sp is not None else [rec['search_text']]
        srch,capped=cap_tokens(parts,512-ntok(head)-1)
        rec['search_text']=srch
        if capped: rec['flags']=rec['flags']+['search_text_capped']
    rec['embed_text']=head+(f"\\n{rec['search_text']}" if rec['search_text'] else '')
    rec['tokens']=ntok(rec['text']); rec['embed_tokens']=ntok(rec['embed_text'])
'''+s[i1:]
open(p,'w').write(s)
