"""numbers that differ between the MinerU draft and the Claude Code table -> img/<rid>.numdiff.json and numdiff_all.json"""
import sys,json,collections,difflib
sys.path.insert(0,'out/tables_3a3'); sys.path.insert(0,'out/tables_3a')
from score3 import P,delatex,loose
from score import nums
from common import norm
W='out/tables_v1_work'
def mineru(rid):
    raw=json.load(open(f'{W}/mineru_raw/{rid}.json'))['raw']; p=P(); p.feed(raw if isinstance(raw,str) else '')
    cells=[dict(r=c['r'],c=c['c'],text=norm(delatex(c['t']))) for t in p.tables for c in t['cells']]
    return cells or [dict(r=0,c=0,text=norm(delatex(str(raw or ''))))]
ALL=[]
MAN=json.load(open(f'{W}/img_crops/manifest.json'))
for m in MAN:
    rid=m['region_id']; j=json.load(open(f'{W}/img/{rid}.json')); mc=mineru(rid)
    R=collections.Counter(n for c in j['cells'] for n in nums(c['text'])); M=collections.Counter(n for c in mc for n in nums(c['text']))
    miss,extra=R-M,M-R; out=[]
    G=[(c['r'],c['c']) for c in mc]; same=(max(r for r,_ in G),max(k for _,k in G))==(max(c['r'] for c in j['cells']),max(c['c'] for c in j['cells']))
    at={(c['r'],c['c']):c for c in mc}
    for c in j['cells']:
        if not c['text']: continue
        sim=lambda x:difflib.SequenceMatcher(None,loose(c['text']),loose(x['text'])).ratio()
        pos=at.get((c['r'],c['c'])) if same else None
        best=max(mc,key=lambda x:(round(sim(x),3),-abs(x['r']-c['r'])-abs(x['c']-c['c'])))
        a=collections.Counter(nums(c['text'])); b=collections.Counter(nums(best['text']))
        bp=collections.Counter(nums(pos['text'])) if pos else None
        # differs if no MinerU cell (same position, or most similar text) holds the same numbers
        if a!=b and a!=bp:
            mm=pos if pos and sim(pos)>=sim(best)-0.15 else best; b=collections.Counter(nums(mm['text']))
            out.append(dict(rid=rid,page=m['page'],cell=[c['r'],c['c']],claude=c['text'],mineru=mm['text'],claude_numbers=sorted((a-b).elements()),mineru_numbers=sorted((b-a).elements())))
    rec=dict(rid=rid,page=m['page'],only_claude=dict(miss),only_mineru=dict(extra),cells=out)
    json.dump(rec,open(f'{W}/img/{rid}.numdiff.json','w'),indent=1,ensure_ascii=False); ALL.append(rec)
json.dump(ALL,open(f'{W}/numdiff_all.json','w'),indent=1,ensure_ascii=False)
print('tables with differing numbers',sum(bool(r['only_claude'] or r['only_mineru'] or r['cells']) for r in ALL),'cells',sum(len(r['cells']) for r in ALL))
