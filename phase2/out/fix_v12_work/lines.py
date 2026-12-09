import json,sys,numpy as np
from PIL import Image
S=200/72
def detect(t,pad=2):
    pg=t['page']; im=Image.open(f'../pages/page_{pg:04d}.png').convert('L'); W,H=im.size
    l,tp,r,b=t['l'],t['t'],t['r'],t['b']
    x0=max(int((l-pad)*S),0);x1=min(int((r+pad)*S),W);y0=max(int((tp-pad)*S),0);y1=min(int((b+pad)*S),H)
    a=np.array(im.crop((x0,y0,x1,y1)))<140
    h,w=a.shape
    def runs(mask):
        idx=np.where(mask)[0]; out=[]
        if len(idx)==0: return out
        s=p=idx[0]
        for i in idx[1:]:
            if i>p+3: out.append((s+p)/2); s=i
            p=i
        out.append((s+p)/2); return out
    # horizontal lines: rows with a long dark run
    def longest(arr,axis):
        # longest consecutive run per row (axis=1) / column (axis=0)
        A=arr if axis==1 else arr.T
        res=np.zeros(A.shape[0])
        for i,row in enumerate(A):
            d=np.diff(np.concatenate([[0],row.astype(int),[0]])); st=np.where(d==1)[0]; en=np.where(d==-1)[0]
            res[i]=(en-st).max() if len(st) else 0
        return res
    hl=longest(a,1); vl=longest(a,0)
    rows=runs(hl>0.5*w); cols=runs(vl>0.5*h)
    cv=lambda v,o:[(v_+o)/S for v_ in v]
    return cv(rows,y0),cv(cols,x0)
if __name__=='__main__':
    T={}
    for l in open('out/tables_v7.jsonl'):
        t=json.loads(l)
        if any(not c.get('box') for c in t['cells']): T[t['region_id']]=t
    for rid,t in T.items():
        r,c=detect(t); print(rid,t['page'],'rows',len(r),'need',t['n_rows']+1,'cols',len(c),'need',t['n_cols']+1)
