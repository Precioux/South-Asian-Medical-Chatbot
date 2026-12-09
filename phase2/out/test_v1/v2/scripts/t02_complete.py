import sys; sys.path.insert(0,'out/test_v1/v2/scripts')
from lib import *
DROP=set('•Ε�￾')
def charset(s,p):
    s=clean(decode(p,s))
    return collections.Counter(ch for ch in s if not ch.isspace() and ch not in DROP and unicodedata.category(ch) not in('Co','Cc','Cf'))
def toks(strings,p): 
    out=[]
    for s in strings:
        out+=[t for t in re.split(r'\s+',clean(decode(p,s)).replace('•',' ').replace('Ε',' ')) if t]
    return out
def nums(tk): return collections.Counter(n for t in tk for n in NUM.findall(t))
def map_words(p):
    ws=[];outside=[]
    for r in PAGE[p]:
        ws+=r.get('words') or []
        outside+=r.get('words_outside_cells') or []
        for c in r.get('cells') or []: ws+=c['words']
    return ws,outside
def map_strings(p):
    S=[];info=[]
    kids=collections.defaultdict(list)
    for r in PAGE[p]:
        if r.get('parent_id') is not None: kids[r['parent_id']].append(r)
    for r in PAGE[p]:
        if TEXTLIKE(r):
            if r.get('in_table') is None: S.append((r['region_id'],r['text'] or ''))
        elif r['type']=='table':
            if r.get('image_table'):
                S+= [(r['region_id'],c['text']) for c in r['cells'] if c['words']]
            else: S+=[(r['region_id'],c['text']) for c in r['cells']]
            S+=[(r['region_id'],' '.join(w[5] for w in r.get('words_outside_cells') or []))]
        else:
            ti=r.get('text_inside')
            if ti:
                # text_inside is counted only for what no text region / cell of this page already holds
                have=''.join(clean(k.get('text')) for k in PAGE[p] if TEXTLIKE(k)).replace(' ','')
                extra=[ln for ln in ti.split('\n') if clean(ln).replace(' ','') not in have]
                if extra: info.append((p,r['region_id'],extra))
            if r.get('words'): S.append((r['region_id'],' '.join(w[5] for w in r['words'])))
    return S,info
res={'words':[], 'text':[]}; numres=[]; tokres=[]; outside_rows=[]; ti_info=[]
tot=collections.Counter()
for p in range(1,475):
    pw=[w[4] for w in poppler()[p]]
    pdfium_s=''.join(c[0] for c in chars(p))
    mw,out=map_words(p)
    for w in out: outside_rows.append((p,w[5],w[1:5]))
    S,info=map_strings(p); ti_info+=info
    A=charset(' '.join(w[5] for w in mw+out),p); B=charset(' '.join(s for _,s in S),p)
    E1=charset(' '.join(pw),p); E2=charset(pdfium_s,p)
    tot['pages']+=1; tot['engine_chars_poppler']+=sum(E1.values()); tot['engine_words_poppler']+=len(toks(pw,p))
    tot['map_words']+=len(mw); tot['outside']+=len(out)
    for name,M in (('words',A),('text',B)):
        m1,x1,m2,x2=E1-M,M-E1,E2-M,M-E2
        # real only if both engines agree
        miss=m1&m2; extra=x1&x2
        if miss or extra or m1 or x1 or m2 or x2:
            res[name].append((p,''.join(sorted(miss.elements()))[:200],''.join(sorted(extra.elements()))[:200],''.join(sorted(m1.elements()))[:120],''.join(sorted(x1.elements()))[:120],''.join(sorted(m2.elements()))[:120],''.join(sorted(x2.elements()))[:120]))
    # tokens and numbers (word arrays) vs poppler
    ET=toks(pw,p); MT=toks([w[5] for w in mw+out],p)
    mt=collections.Counter(ET)-collections.Counter(MT); xt=collections.Counter(MT)-collections.Counter(ET)
    for w in [w[5] for w in mw+out]:
        for a,b in CARET.findall(w):
            pass
    if mt or xt: tokres.append((p,' | '.join(mt.elements()),' | '.join(xt.elements())))
    for name,tk in (('words',MT),('text',toks([s for _,s in S],p))):
        n1=nums(ET)-nums(tk); n2=nums(tk)-nums(ET)
        n1,n2=reconcile(n1,n2,[w[5] for w in mw+out]+[x for _,x in S])
        if n1 or n2: numres.append((name,p,' | '.join(n1.elements()),' | '.join(n2.elements())))
for k in res: write_csv(f't02_chars_{k}.csv',['page','missing_both_engines','extra_both_engines','missing_vs_poppler','extra_vs_poppler','missing_vs_pdfium','extra_vs_pdfium'],res[k])
write_csv('t02_tokens_words.csv',['page','poppler_tokens_not_in_map','map_tokens_not_in_poppler'],tokres)
write_csv('t02_numbers.csv',['map_side','page','numbers_missing','numbers_extra'],numres)
write_csv('t02_words_outside_cells.csv',['page','word','box'],outside_rows)
json.dump(ti_info,open(f'{T}/t02_text_inside_not_in_regions.json','w'),ensure_ascii=False,indent=1)
print(dict(tot))
for k,v in res.items():
    real=[x for x in v if x[1] or x[2]]
    print(k,'pages with any diff',len(v),'pages where both engines agree on diff',len(real))
    for x in real[:80]: print('  p',x[0],'MISS',x[1][:90],'EXTRA',x[2][:90])
print('token-diff pages',len(tokres),'number-diff',collections.Counter(x[0] for x in numres))
for x in numres: print('  ',x[0],x[1],'miss',x[2][:100],'| extra',x[3][:100])
print('outside cells words',len(outside_rows),collections.Counter(o[0] for o in outside_rows))
print('text_inside lines not in text regions',len(ti_info),[(a,b,c[:3]) for a,b,c in ti_info][:10])
