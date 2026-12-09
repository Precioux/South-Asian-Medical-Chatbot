"""page_text_v7 / tables_v3 / map_filled_v2 = previous version with the underlined signs converted. Nothing else changes."""
import json,os,csv,collections
W='out/fix_v7_work'; D=json.load(open(f'{W}/detect.json'))['cases']
assert all(c['sign'] in '<>+' for c in D)          # '=' is report only
FILES=[('out/page_text_v6.jsonl','out/page_text_v7.jsonl'),('out/tables_v2.jsonl','out/tables_v3.jsonl'),('out/map_filled_v1.jsonl','out/map_filled_v2.jsonl')]
inside=lambda b,c:b[0]-0.3<=(c['glyph'][0]+c['glyph'][2])/2<=b[2]+0.3 and b[1]-0.3<=(c['glyph'][1]+c['glyph'][3])/2<=b[3]+0.3
def sub(s,c):
    assert s.count(c['sign'])==1,(s,c['page']); return s.replace(c['sign'],c['new'])
log=[]
for src,dst in FILES:
    assert not os.path.exists(dst),dst
    lines=open(src,encoding='utf-8').read().split('\n')
    hits=collections.Counter(); out=[]
    for line in lines:
        if not line: out.append(line); continue
        r=json.loads(line); cases=[(k,c) for k,c in enumerate(D) if c['page']==r['page'] and inside((r['l'],r['t'],r['r'],r['b']),c)]
        changed=False
        for k,c in cases:
            def note(field,a,b):
                global changed; changed=True; hits[k]+=1; log.append((dst,c['page'],r['region_id'],field,a,b,c['line']))
            for n,cell in enumerate(r.get('cells') or []):
                if cell.get('box') and inside(cell['box'],c):
                    a=cell['text']; cell['text']=sub(a,c) if a.count(c['sign'])==1 else None
                    if cell['text'] is None:      # several signs in one cell: the nth in reading order
                        raise SystemExit(f'ambiguous cell {r["region_id"]} {a!r}')
                    note(f'cells[r{cell["row"]}c{cell["col"]}].text',a,cell['text'])
                    for w in cell.get('words') or []:
                        if isinstance(w,list) and inside(w[1:5],c): a=w[5]; w[5]=sub(a,c); note(f'cells[r{cell["row"]}c{cell["col"]}].words',a,w[5])
                        elif isinstance(w,dict) and inside((w['x0'],w['y0'],w['x1'],w['y1']),c): a=w['text']; w['text']=sub(a,c); note('cells.words',a,w['text'])
            wi=r.get('words_inside')
            if isinstance(wi,dict):
                for w in wi['words']:
                    if inside((w['x0'],w['y0'],w['x1'],w['y1']),c): a=w['text']; w['text']=sub(a,c); note('words_inside',a,w['text'])
            for w in r.get('words') or []:
                if isinstance(w,list) and inside(w[1:5],c): a=w[5]; w[5]=sub(a,c); note('words',a,w[5])
            if r.get('text') and c['sign'] in r['text'] and r['type'] not in('table','picture','page_background'):
                a=r['text']; r['text']=sub(a,c); note('text',a,r['text'])
        if changed:
            sep=(',',':') if '":' in line and '": ' not in line[:200] else (', ',': ')
            assert json.dumps(json.loads(line),ensure_ascii=False,separators=sep)==line,'serialisation differs'
            line=json.dumps(r,ensure_ascii=False,separators=sep)
        out.append(line)
    open(dst,'w',encoding='utf-8').write('\n'.join(out))
    print(dst,'changed lines',sum(a!=b for a,b in zip(lines,out)),'hits per case',dict(hits))

# ---- checks
def leaves(o,path=''):
    if isinstance(o,dict):
        yield path+'{}',tuple(o)
        for k,v in o.items(): yield from leaves(v,path+'.'+str(k))
    elif isinstance(o,list):
        yield path+'[]',len(o)
        for i,v in enumerate(o): yield from leaves(v,f'{path}[{i}]')
    else: yield path,o
for src,dst in FILES:
    A=[json.loads(l) for l in open(src) if l.strip()]; B=[json.loads(l) for l in open(dst) if l.strip()]
    assert len(A)==len(B); nd=0
    for a,b in zip(A,B):
        x=dict(leaves(a)); y=dict(leaves(b)); assert x.keys()==y.keys()
        for k in x:
            if x[k]!=y[k]:
                nd+=1; assert isinstance(x[k],str) and x[k].replace('>','≥').replace('<','≤')==y[k],(k,x[k],y[k])
    for f in ('parent_id','caption_of','continues_from','docling_ref'):
        assert sum(r.get(f) is not None for r in A)==sum(r.get(f) is not None for r in B)
    ids={r['region_id'] for r in B}
    if 'tables' not in dst:
        assert all(r[f] in ids for r in B for f in('parent_id','caption_of','continues_from') if r.get(f) is not None)
    print(dst,'strings changed',nd,'(only sign substitutions); Rule A/B counts ok; size',os.path.getsize(src),'->',os.path.getsize(dst))
with open('out/underlined_signs.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['page','region_id','table_cell','printed_sign','text_layer','before','after','line_box_x0_y0_x1_y1','checked_on_page_image'])
    for c in D:
        L=[x for x in log if x[0].endswith('map_filled_v2.jsonl') and x[1]==c['page'] and x[6]==c['line'] and x[3].endswith('.text')]
        x=L[0]; w.writerow([c['page'],x[2],x[3].split('.')[0],c['new'],c['sign'],x[4],x[5],' '.join(map(str,c['line'])),'confirmed at 8x zoom (fix_v7_work/figs/cases_zoom.png)'])
json.dump(log,open(f'{W}/apply_log.json','w'),ensure_ascii=False,indent=1)
