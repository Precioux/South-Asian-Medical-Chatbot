import sys,random,json
sys.path.insert(0,'out/test_v3/scripts')
from t07c_render import *
rev=[r['region_id'] for r in R if r['type']=='table' and r['verified']=='reviewed']
img=[r['region_id'] for r in R if r['type']=='table' and r['verified'] is False]
S=sorted(random.Random(20261210).sample(rev,15),key=lambda i:ID[i]['page'])
json.dump(dict(reviewed=S,image=img),open(f'{T}/t07_samples.json','w'))
print([(ID[i]['page'],i) for i in S]); print(len(img),[(ID[i]['page'],i) for i in img])
for k in range(0,15,3): print(stack(S[k:k+3],f'rev_{k//3}'))
