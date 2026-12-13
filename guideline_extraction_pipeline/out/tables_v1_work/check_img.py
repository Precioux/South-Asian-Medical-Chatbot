import sys,json
sys.path.insert(0,'out/tables_3b')
from lib import shape
for r in sys.argv[1:]:
    j=json.load(open(f'out/tables_v1_work/img/{r}.json'))
    print(r,'is_table',j['is_table'],'rows,cols,holes,overlaps',shape(j['cells']) if j['cells'] else None)
