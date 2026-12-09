import json,re,collections
R=[json.loads(l) for l in open('out/page_text_v5.jsonl')]
BY={r['region_id']:r for r in R}
PAGE=collections.defaultdict(list)
for r in R: PAGE[r['page']].append(r)
PICS=json.load(open('out/figures_v1_work/manifest.json'))
CHANGED={865:'chart',6815:'flowchart',7667:'photo_ecg_clinical',3152:'flowchart',3160:'flowchart',6523:'photo_ecg_clinical'}
CLS={m['region_id']:CHANGED.get(m['region_id'],m['class_3c']) for m in PICS}
FIG=[m['region_id'] for m in PICS if CLS[m['region_id']] not in('table','other')]
CAP_RE=re.compile(r'^\W*(figure|fig\.?|algorithm|graphic)\s*[-_ :.]?\s*(\d+)',re.I)
def inter(a,b): return max(0,min(a['r'],b['r'])-max(a['l'],b['l']))
def area(a): return max(0,a['r']-a['l'])*max(0,a['b']-a['t'])
def nested_in(rid):
    a=BY[rid]; best=None
    for b in PAGE[a['page']]:
        if b['region_id']!=rid and b['region_id'] in CLS and b['type']=='picture' and area(b)>area(a):
            ov=inter(a,b)*max(0,min(a['b'],b['b'])-max(a['t'],b['t']))
            if ov>=0.9*area(a) and (best is None or area(b)<area(best)): best=b
    return best and best['region_id']
