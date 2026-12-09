import json,fitz,sys
sys.path.append('/mnt/__STORAGE__/scratch/__USERNAME__/ml/phase2/out/tables_3a/libs')
rs=[json.loads(l) for l in open('out/page_text_v5.jsonl')]
dl=json.load(open('out/docling_raw.json'))
doc=fitz.open('../data/source.pdf')
tabs=[r for r in rs if r['type']=='table']
byp={}
for r in rs: byp.setdefault(r['page'],[]).append(r)
out=[]
for r in tabs:
    p=r['page']; pg=doc[p-1]
    box=fitz.Rect(r['l']-2,r['t']-2,r['r']+2,r['b']+2)
    nh=nv=0
    for d in pg.get_drawings():
        for it in d['items']:
            if it[0]=='l':
                a,b=it[1],it[2]
                if box.contains(a) and box.contains(b):
                    if abs(a.y-b.y)<1 and abs(a.x-b.x)>10: nh+=1
                    elif abs(a.x-b.x)<1 and abs(a.y-b.y)>10: nv+=1
            elif it[0]=='re':
                q=it[1]
                if box.intersects(q) and (q.width<2 or q.height<2) and max(q.width,q.height)>10:
                    if q.height<2: nh+=1
                    else: nv+=1
    gd=dl['tables'][int(r['docling_ref'].split('/')[-1])]['data']
    spans=sum(1 for c in gd['table_cells'] if c.get('row_span',1)>1 or c.get('col_span',1)>1)
    pic=[x for x in byp[p] if x['type']=='picture' and fitz.Rect(x['l'],x['t'],x['r'],x['b']).intersects(box) and (fitz.Rect(x['l'],x['t'],x['r'],x['b'])&box).get_area()>0.5*box.get_area()]
    nxt=[x for x in byp.get(p+1,[]) if x['type']=='table' and x['order']<=3]
    nxtfirst = any(x['t']<110 for x in nxt)
    cont = (r['b']>650 and nxtfirst)
    out.append(dict(region_id=r['region_id'],page=p,words=r['words_inside']['count'],hlines=nh,vlines=nv,spans=spans,nrows=gd['num_rows'],ncols=gd['num_cols'],inpic=bool(pic),cont=cont,area=round((r['r']-r['l'])*(r['b']-r['t']))))
json.dump(out,open('out/tables_3a/table_features.json','w'))
import collections
print(len(out))
for o in out:
    if o['page'] in (115,116,282,340,341,405,421,169): print(o)
