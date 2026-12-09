"""Apply a by-eye fix spec. usage: fix_build.py <rid> [--final]   reads out/tables_3b/fix/<rid>.json, writes <rid>.built.json + <rid>.png"""
import sys; sys.path.insert(0,'out/tables_3b')
from lib import *
def auto():
    return {t['region_id']:t for t in json.load(open(D+'/auto.json'))}
def build(t,spec):
    words=t['words']; out={int(k):v for k,v in spec.get('outside',{}).items()}
    if 'rows' in spec:                       # own boundaries
        R,C=spec['rows'],spec['cols']; M=spec.get('merges',[]); cells=[]
        cov={(i,j):(m[0],m[1]) for m in M for i in range(m[0],m[2]+1) for j in range(m[1],m[3]+1)}
        for i in range(len(R)-1):
            for j in range(len(C)-1):
                if cov.get((i,j),(i,j))!=(i,j): continue
                i1,j1=next(((m[2],m[3]) for m in M if (m[0],m[1])==(i,j)),(i,j))
                cells.append(dict(r=i,c=j,rs=i1-i+1,cs=j1-j+1,box=[C[j],R[i],C[j1+1],R[i1+1]]))
    else:
        base=spec.get('base','docling')
        if base=='pymupdf': cells=fill_holes(pm_grid(t['page'],t['box'])[0])
        else: cells=[{k:c[k] for k in ('r','c','rs','cs','box')} for c in t['cells']]
    assign(cells,words)
    ids=[set(c['word_ids']) for c in cells]
    byid={w['id']:w for w in words}
    for w,rc in list(spec.get('moves',{}).items())+[(k,None) for k in out]:
        w=int(w); assert w in byid, f'no word {w}'
        for s in ids: s.discard(w)
        if rc is not None:
            k=[k for k,c in enumerate(cells) if [c['r'],c['c']]==list(rc)]; assert k,f'no cell {rc}'; ids[k[0]].add(w)
    for c,s in zip(cells,ids):
        ws=[byid[i] for i in sorted(s)]; c['word_ids']=[w['id'] for w in ws]; c['text']=join(ws)
    used=collections.Counter(i for c in cells for i in c['word_ids'])
    nr,nc,holes,over=shape(cells)
    return dict(region_id=t['region_id'],page=t['page'],box=t['box'],n_rows=nr,n_cols=nc,header_rows=spec['header_rows'],cells=sorted(cells,key=lambda c:(c['r'],c['c'])),
                outside={str(k):[byid[k]['text'],v] for k,v in out.items()},missing=[(i,byid[i]['text']) for i in byid if i not in used and i not in out],
                dup=[i for i,n in used.items() if n>1],holes=holes,overlaps=over,action=spec['action'],note=spec.get('note',''))
if __name__=='__main__':
    rid=int(sys.argv[1]); t=auto()[rid]; spec=json.load(open(f'{D}/fix/{rid}.json'))
    b=build(t,spec); json.dump(b,open(f'{D}/fix/{rid}.built.json','w'),indent=1,ensure_ascii=False)
    draw(b,f'{D}/fix/{rid}.png',dpi=120)
    print(f"{rid} p{b['page']} {b['n_rows']}x{b['n_cols']} header_rows={b['header_rows']} MISSING={b['missing']} TWICE={b['dup']} holes={b['holes']} overlaps={b['overlaps']}")
    print(grid_text(b))
