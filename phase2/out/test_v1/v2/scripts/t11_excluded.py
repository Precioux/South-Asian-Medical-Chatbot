from lib import *
import csv
E=[r for r in R if r['excluded']]
print('excluded regions',len(E),'of',len(R))
print('by reason',collections.Counter((r['exclude_reason'],r['type']) for r in E))
csvrows=list(csv.reader(open('out/excluded.csv',encoding='utf-8')))
print('excluded.csv header',csvrows[0],'rows',len(csvrows)-1)
idc=csvrows[0].index('region_id') if 'region_id' in csvrows[0] else None
if idc is not None:
    s={int(x[idc]) for x in csvrows[1:]}
    m={r['region_id'] for r in E}
    print('in csv not map',len(s-m),sorted(s-m)[:5],'in map not csv',len(m-s),sorted(m-s)[:5])
bad=[r for r in R if bool(r['excluded'])!=bool(r.get('exclude_reason'))]
print('excluded/reason inconsistent',len(bad))
CLIN=re.compile(r'\d\s*(?:mg|g|kg|ml|mL|L|mmol|mEq|μg|µg|mcg|%|h\b|hours?|min|mmHg|bpm|days?|weeks?|IU|U/|°C)(?![A-Za-z])|[<>≤≥]\s*=?\s*\d',)
fails=[]
for r in E:
    s=r.get('text') or ''
    s+=' '+' '.join(c['text'] for c in r.get('cells') or [])+' '+(r.get('text_inside') or '' if isinstance(r.get('text_inside'),str) else ' '.join(map(str,r.get('text_inside') or [])))
    isfloat=r['type'] in('table','picture')
    hit=CLIN.findall(s)
    if isfloat or hit:
        fails.append((r['page'],r['region_id'],r['type'],r['exclude_reason'],len(hit),r.get('figure_class'),s.strip()[:200]))
write_csv('t11_excluded_floats_or_numbers.csv',['page','region_id','type','reason','n_unit_hits','figure_class','text'],fails)
print('excluded floats / clinical-number regions',len(fails))
print(collections.Counter((f[3],f[2]) for f in fails))
for f in fails:
    if f[3] not in ('reference_list','references') or f[2] in('table','picture'): print(f[0],f[1],f[2],f[3],f[4],f[5],f[6][:90])
print('--- reference-list excluded with unit hits')
for f in fails:
    if f[3] in('reference_list','references') and f[2] not in('table','picture'): print(f[0],f[1],f[6][:160])
# is every excluded reference line really a reference?
print('--- reference-zone regions that do not look like a citation')
cit=re.compile(r'(19|20)\d\d|doi|http|www\.|et al|\bpp?\.|\d+\s*[:;]\s*\d+|Journal|Guideline|J\b|Med|Edition|\bed\b',re.I)
for r in E:
    if 'ref' in r['exclude_reason'].lower() and TEXTLIKE(r) and not cit.search(r.get('text') or '') and not re.fullmatch(r'\W*(references?|reference list)\W*',(r.get('text') or ''),re.I):
        print(r['page'],r['region_id'],r['type'],repr((r.get('text') or '')[:120]))
for i in (4730,373,346):
    r=ID[i]; print(i,r['page'],r.get('hidden_under_picture'),r['excluded'],r.get('exclude_reason'),repr(r['text']),r.get('hidden_paint_order'))
for r in R:
    if r['page'] in(237,16) and r['type']=='picture': print(r['page'],r['region_id'],r['excluded'],repr(r.get('text_inside'))[:300])
print([ (r['region_id'],r['excluded']) for r in R if r.get('hidden_under_picture')])
print(open('out/excluded_protected.csv').read())
