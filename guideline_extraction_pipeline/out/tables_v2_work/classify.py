"""Class of every picture region, decided by looking at figs/sheet_*.png (# = tile number = index in pictures.json)."""
import json,collections,csv
W='out/tables_v2_work'
M=json.load(open(W+'/pictures.json'))
def s(x):
    out=set()
    for p in x.split():
        a,_,b=p.partition('-'); out|=set(range(int(a),int(b or a)+1))
    return out
C=dict(table=s('25 30 77 117 140 146 147 162 183-185 188'),
 flowchart=s('31-34 40-42 46-50 52-56 66 67 70-72 78 79 81 82 88 90 92-99 109-114 116 118-122 127 132 133 135-139 141 142 145 148 149 154 155 159 170 174 179-182 186 187 189 193-196 198-204'),
 chart=s('51 171 172 197'),
 photo_ecg_clinical=s('26-29 35-39 43-45 57 60-65 73-76 80 83-87 89 91 100-108 115 123-126 128-131 143 144 150-153 156-158 160 161 163-169 175-178 190'),
 other=s('0-24 58 59 68 69 134 173 191 192'))
cls={}
for k,v in C.items():
    for i in v: assert i not in cls,(i,k,cls[i]); cls[i]=k
assert set(cls)==set(range(len(M))),sorted(set(range(len(M)))^set(cls))
# pictures classed table: where the table is
HAVE={865:'table 866 (data rows above a chart), in v1',3297:'9379 in v1 (reference)',6815:'9377 in v1 (flowchart above the grid)',7101:'9378 in v1',7130:'7129 in v1',7667:'7668 in v1 (drawings above the grid)',8279:'8280 in v1'}
for i,m in enumerate(M): m['class']=cls[i]; m['table_status']=(HAVE.get(m['region_id'],'NEW') if cls[i]=='table' else None)
json.dump(M,open(W+'/picture_classes.json','w'),indent=0)
with open(W+'/picture_classes.csv','w') as f:
    w=csv.writer(f); w.writerow(['region_id','page','l','t','r','b','class','table_status'])
    for m in M: w.writerow([m['region_id'],m['page'],*[round(v,1) for v in m['box']],m['class'],m['table_status'] or ''])
print(len(M),dict(collections.Counter(cls.values())))
for m in M:
    if m['class']=='table': print(m['page'],m['region_id'],[round(v) for v in m['box']],m['table_status'])
