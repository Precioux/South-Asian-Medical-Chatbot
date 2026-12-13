import sys; sys.path.insert(0,'out/test_v7/retest/scripts')
from lib import *
DROP=set('•Ε�￾')
def cs(s,p):
    s=clean(decode(p,s))
    return collections.Counter(ch for ch in s if not ch.isspace() and ch not in DROP and unicodedata.category(ch) not in('Co','Cc','Cf'))
def toks(ss,p):
    out=[]
    for s in ss: out+=[t for t in re.split(r'\s+',clean(decode(p,s)).replace('•',' ').replace('Ε',' ')) if t]
    return out
rows=[];tot=collections.Counter();outside=[];numrows=[]
for p in range(1,475):
    if p in(4,5,6,7,8): continue
    mw=[];out=[];strings=[]
    for r in PAGE[p]:
        mw+=r.get('words') or []; out+=r.get('words_outside_cells') or []
        for c in r.get('cells') or []: mw+=c['words']
        if TEXTLIKE(r) and r.get('in_table') is None: strings.append(r['text'] or '')
        if r['type']=='table':
            strings+=[c['text'] for c in r['cells'] if (not r.get('image_table')) or c['words']]
    for w in out: outside.append((p,w[5]))
    allw=mw+out
    pw=[w[4] for w in poppler()[p]]
    pd=''.join(c[0] for c in chars(p))
    A=cs(' '.join(w[5] for w in allw),p)      # words fields
    B=cs(' '.join(strings+[w[5] for w in out]),p)  # text/cell strings (+ outside words)
    E1=cs(' '.join(pw),p); E2=cs(pd,p)
    tot['pages']+=1; tot['poppler_tokens']+=len(toks(pw,p)); tot['map_word_tokens']+=len(allw)
    for nm,M in(('words',A),('strings',B)):
        miss=(E1-M)&(E2-M); extra=(M-E1)&(M-E2)
        d1=(E1-M)+(M-E1)
        if miss or extra: rows.append((p,nm,''.join(sorted(miss.elements()))[:150],''.join(sorted(extra.elements()))[:150]))
        tot['chars_'+nm+'_bad']+=sum(miss.values())+sum(extra.values())
    # numbers: tokens-level
    nm_=collections.Counter(n for t in toks([w[5] for w in allw],p) for n in NUM.findall(t))
    ne=collections.Counter(n for t in toks(pw,p) for n in NUM.findall(t))
    ms,ex=reconcile(ne-nm_,nm_-ne,[w[5] for w in allw])
    # tolerate: engines (poppler) alone; require pdfium agree
    pdn=collections.Counter(NUM.findall(clean(pd)))
    mm=collections.Counter(NUM.findall(' '.join(clean(decode(p,w[5])) for w in allw)))
    ms2,ex2=reconcile(pdn-mm,mm-pdn,[w[5] for w in allw])
    real_m=ms&ms2; real_x=ex&ex2
    tot['num_total']+=sum(ne.values())
    if real_m or real_x: numrows.append((p,dict(real_m),dict(real_x)))
    # duplication: each word box appears once
    keys=[(w[0],round(w[1],1),round(w[2],1),w[5]) for w in allw]
    dup=len(keys)-len(set(keys)); tot['dup_boxes']+=dup
    if dup: rows.append((p,'dupbox',dup,''))
write_csv('t02_char_diffs.csv',['page','kind','missing_in_map','extra_in_map'],rows)
print(dict(tot)); print('pages with char diffs',len(set(r[0] for r in rows)))
print('num pages with number diffs',len(numrows)); 
for r in numrows[:30]: print(r)
print('outside',outside)
for r in rows[:40]: print(r)
