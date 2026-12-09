import sys,json,collections,difflib,csv; sys.path.insert(0,'out/fix_v9_work')
from order_lib import *
M=[json.loads(l) for l in open('out/map_filled_v3.jsonl')]
def moved(a,b):
    sm=difflib.SequenceMatcher(None,[tuple(x[1:5]) for x in a],[tuple(x[1:5]) for x in b],autojunk=False)
    keep=set()
    for i,j,n in sm.get_matching_blocks(): keep.update(range(i,i+n))
    return [a[i] for i in range(len(a)) if i not in keep]
def hit(w,ws):
    t=w[5]
    return bool(NUMRE.search(t) or SIGN.search(t) or UNIT.fullmatch(t.strip('().,;:')))
out=[]
for r in M:
    items=[('region',r.get('words') or [])]+[(f"cell {c['row']},{c['col']}",c['words']) for c in r.get('cells') or []]
    for kind,ws in items:
        if len(ws)<2: continue
        p=printed(ws)
        if p==ws: continue
        mv=moved(ws,p)
        out.append(dict(page=r['page'],region_id=r['region_id'],type=r['type'],where=kind,excluded=r['excluded'],parent=r.get('parent_id'),
            numeric=any(hit(w,ws) for w in mv),region_has_number=any(NUMRE.search(w[5]) for w in ws),nlines=len(lines_of(ws)),
            moved=[w[5] for w in mv],before=' '.join(w[5] for w in ws),after=' '.join(w[5] for w in p)))
json.dump(out,open('out/fix_v9_work/order_candidates.json','w'),ensure_ascii=False,indent=0)
c=collections.Counter()
def marker_only(o): return len(o['moved'])<=1 and all(len(m)<=3 and (m in('•','-','o','■','▪','❖','✓','➢','–') or m.rstrip('.)-').isdigit() or len(m)==1) for m in o['moved'])
for o in out: c[(o['excluded'],marker_only(o),o['numeric'])]+=1
print(len(out),c)
for o in out:
    if not marker_only(o) and not o['excluded']:
        print(f"p{o['page']} {o['region_id']} {o['where']} n={int(o['numeric'])} {o['moved'][:8]}\n   - {o['before'][:150]}\n   + {o['after'][:150]}")
