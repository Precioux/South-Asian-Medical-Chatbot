import sys; sys.path.insert(0,'out/test_v7/retest/scripts')
from lib import *
UNITS=r'(?:%|°C|mmHg|mmol/L|mmol|mg/kg/day|mg/kg|mg/dL|mg|mcg|µg|μg|ug|mL/kg|ml/kg|mL|ml|kg|g/dL|g|L|IU|units?|U|mEq|bpm|min|hours?|hrs?|h|cm|mm|m2|sec|s|J|joules?|days?|weeks?|years?|yrs?)'
PAT=re.compile(r'(?<![\w.])(?:(?:>=|<=|≥|≤|>|<|=|±|\+|~|∼)\s?)?\d+(?:[.,]\d+)?(?:\s?[-–]\s?\d+(?:[.,]\d+)?)?\s?(?:'+UNITS+r')(?![A-Za-z])|(?:>=|<=|≥|≤|>|<|=|±)\s?\d+(?:[.,]\d+)?')
n=lambda s:re.sub(r'[\s\^_]','',clean(s)).replace('–','-').replace('−','-').replace('μ','µ').replace('∼','~')
tot=collections.Counter(); bad=[]
for p in range(1,475):
    if p in range(4,9): continue
    big=[]
    for r in PAGE[p]:
        if TEXTLIKE(r): big.append(r['text'] or '')
        for c in r.get('cells') or []: big.append(c['text'])
        for w in r.get('words_outside_cells') or []: big.append(w[5])
        if r['type']=='picture': big.append(r.get('text_inside') or ''); 
    B=n(decode(p,' '.join(big)))
    # also pairs where a table row separates number and unit into neighbouring cells: join without separators
    txt=''.join(c[0] for c in chars(p))
    txt=decode(p,txt)
    for line in re.split(r'[\r\n]+',txt):
        L=clean(line)
        for m in PAT.finditer(L):
            s=n(m.group(0)); tot['pairs']+=1
            if s in B: tot['ok']+=1
            else: bad.append((p,m.group(0),L[:80]))
print(dict(tot),'not located',len(bad))
write_csv('t03_not_located.csv',['page','match','line'],bad)
# underlined signs
rows=[]
for c in json.load(open('out/fix_v7_work/detect.json'))['cases']:
    p=c['page']
    big=' '.join((r['text'] or '') for r in PAGE[p] if TEXTLIKE(r))+' '+' '.join(x['text'] for r in PAGE[p] for x in (r.get('cells') or []))
    rows.append((p,c['glyph'],c['sign'],c['new']))
print(rows)
