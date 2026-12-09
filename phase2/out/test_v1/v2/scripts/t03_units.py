import sys; sys.path.insert(0,'out/test_v1/v2/scripts')
from lib import *
from lib import UL
def lines():
    p=0; cur=None; blk=0
    for line in open(f'{V1}/poppler_bbox.html',encoding='utf-8',errors='replace'):
        s=line.strip()
        if s.startswith('<page '): p+=1
        elif s.startswith('<block'): blk+=1
        elif s.startswith('<line'): cur=[]
        elif s.startswith('</line>'): yield p,blk,cur
        elif s.startswith('<word'):
            m=re.match(r'<word xMin="([\d.\-]+)" yMin="([\d.\-]+)" xMax="([\d.\-]+)" yMax="([\d.\-]+)">(.*)</word>',s)
            a,b,c,d,t=m.groups(); t=html.unescape(t)
            for u in UL:
                g=u[1]
                if u[0]==p and float(a)-1<=(g[0]+g[2])/2<=float(c)+1 and float(b)-1<=(g[1]+g[3])/2<=float(d)+1: t=t.replace(u[2],u[3],1)
            cur.append((float(a),float(b),float(c),float(d),t))
# map containers
MW=collections.defaultdict(list)   # page -> (box, text, container)
CT={}
for r in R:
    p=r['page']
    for w in (r.get('words') or []): MW[p].append((w[1:5],w[5],('reg',r['region_id'])))
    for w in (r.get('words_outside_cells') or []): MW[p].append((w[1:5],w[5],('outside',r['region_id'])))
    if TEXTLIKE(r): CT[('reg',r['region_id'])]=r['text']
    elif r['type']!='table': CT[('reg',r['region_id'])]=' '.join(w[5] for w in r.get('words') or [])
    for k,c in enumerate(r.get('cells') or []):
        CT[('cell',r['region_id'],k)]=c['text']
        for w in c['words']: MW[p].append((w[1:5],w[5],('cell',r['region_id'],k)))
def containers(p,w):
    """containers of map words overlapping the engine word box (vertical centre inside, horizontal overlap)"""
    cy=(w[1]+w[3])/2; out=[]
    for b,t,c in MW[p]:
        ov=min(b[2],w[2])-max(b[0],w[0])
        if b[1]-1<=cy<=b[3]+1 and ov>0.4: out.append((ov,c,b,t))
    return out
def sq(s): return re.sub(r'\s','',clean(s)).replace('µ','μ')
UNIT=r'(?:mg|µg|μg|mcg|mmHg|mmol|mEq|mol|ml|mL|dl|dL|kg|g|min|hours?|hrs?|h|H|%|/L|/l)'
PAIR=[('num_unit',re.compile(r'(?<![\d.,])(\d+(?:[.,]\d+)*)\s*('+UNIT+r')(?![A-Za-z])')),
      ('sign_num',re.compile(r'([<>≤≥]=?)\s*(\d+(?:[.,]\d+)*)')),
      ('times10',re.compile(r'(\d+(?:[.,]\d+)*)\s*([×xX*]\s*10\s*\^?\s*\d+)')),
      ('num_perL',re.compile(r'(\d+(?:[.,]\d+)*)\s*(/\s*(?:L|l|min|kg|day|h)(?![A-Za-z]))'))]
L=collections.defaultdict(list)
for p,blk,ws in lines():
    if ws: L[p].append((blk,ws))
checked=0; fails=[]; nomap=[]; bytype=collections.Counter()
for p in range(1,475):
    seq=L[p]
    # logical rows: each line, plus the joint end-of-line/start-of-next-line within one block
    items=[('line',ws) for _,ws in seq]
    for (b1,a),(b2,b) in zip(seq,seq[1:]):
        if b1==b2 and 0< b[0][1]-a[-1][1] < 2.0*(a[-1][3]-a[-1][1]): items.append(('wrap',[a[-1],b[0]]))
    for kind,ws in items:
        s='';owner=[]
        for k,w in enumerate(ws):
            t=decode(p,w[4]).replace('µ','μ')
            if k: s+=' '; owner.append(None)
            s+=t; owner+= [k]*len(t)
        for name,rx in PAIR:
            for m in rx.finditer(s):
                i,j=owner[m.start(1)],owner[m.start(2)]
                if kind=='wrap' and i==j: continue
                if i!=j:
                    gap=ws[j][0]-ws[i][2]
                    if kind=='line' and gap>3*(ws[i][3]-ws[i][1]): continue  # far apart: not "next to" each other
                checked+=1; bytype[(name,kind)]+=1
                a=containers(p,ws[i]); b=containers(p,ws[j])
                ca={x[1] for x in a}; cb={x[1] for x in b}
                if not ca or not cb: nomap.append((p,name,kind,m.group(0),ws[i][:4])); continue
                pair=sq(m.group(1))+sq(m.group(2))
                common=ca&cb
                if any(pair in sq(CT.get(c,'')) for c in common): continue
                # same container but text differs, or split
                anyc=[c for c in ca|cb if pair in sq(CT.get(c,''))]
                if anyc and kind=='line' and i==j: continue
                why='same container, not adjacent in its text' if common else 'SPLIT'
                fails.append((p,name,kind,m.group(0),why,';'.join(map(str,sorted(ca,key=str))),';'.join(map(str,sorted(cb,key=str))),
                              ' || '.join(CT.get(c,'')[:80] for c in sorted(ca,key=str))[:200],' || '.join(CT.get(c,'')[:80] for c in sorted(cb,key=str))[:200]))
write_csv('t03_split_pairs.csv',['page','kind','line_or_wrap','pdf_pair','why','containers_of_part1','containers_of_part2','text1','text2'],fails)
write_csv('t03_pairs_not_located.csv',['page','kind','line_or_wrap','pdf_pair','box'],nomap)
print('pairs checked',checked,dict(bytype)); print('fails',len(fails),collections.Counter((f[4],f[2]) for f in fails),'not located',len(nomap))
for f in fails: print(f[0],f[1],f[2],f[3],'|',f[4],'|',f[5],f[6],'|',f[7][:60],'##',f[8][:60])
for f in nomap[:30]: print('NOLOC',f)
