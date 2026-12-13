"""Step 3b final build, part 1: auto grids with table boxes extended to the full ruled frame, review packets, batches."""
import sys,json,os,collections
sys.path.insert(0,'out/tables_3b')
from lib import *
W='out/tables_v1_work'; R=regions()
auto=json.load(open('out/tables_3b/auto.json'))
def segments(page):
    S=[]
    for d in PDF[page-1].get_drawings():
        for it in d['items']:
            if it[0]=='l' and (abs(it[1].x-it[2].x)<1 or abs(it[1].y-it[2].y)<1): S.append((min(it[1].x,it[2].x),min(it[1].y,it[2].y),max(it[1].x,it[2].x),max(it[1].y,it[2].y)))
            elif it[0]=='re' and (it[1].width<4 or it[1].height<4): S.append(tuple(it[1]))
    return [s for s in S if max(s[2]-s[0],s[3]-s[1])>6]
def touch(a,b,tol=2.5): return a[0]<=b[2]+tol and b[0]<=a[2]+tol and a[1]<=b[3]+tol and b[1]<=a[3]+tol
def frame(t):
    """bbox of the ruling lines connected to the lines inside the table box."""
    S=segments(t['page']); b=t['box']
    comp=[s for s in S if inside(s,(b[0]-3,b[1]-3,b[2]+3,b[3]+3))]; rest=[s for s in S if s not in comp]
    grow=True
    while grow:
        grow=False
        for s in rest[:]:
            if any(touch(s,c) for c in comp): comp.append(s); rest.remove(s); grow=True
    return [min(s[0] for s in comp),min(s[1] for s in comp),max(s[2] for s in comp),max(s[3] for s in comp)] if comp else None
extended=[]
for t in auto:
    t['map_box']=list(t['box'])
    if t['image_table'] or t['source']=='table_in_picture': continue
    f=frame(t)
    if not f: continue
    new=[min(t['box'][0],f[0]),min(t['box'][1],f[1]),max(t['box'][2],f[2]),max(t['box'][3],f[3])]
    if max(t['box'][0]-new[0],t['box'][1]-new[1],new[2]-t['box'][2],new[3]-t['box'][3])<=6: continue
    if any(o is not t and o['page']==t['page'] and touch(new,o['box'],-4) for o in auto): continue
    old={(tuple(w['bbox']),w['text']) for w in t['words']}
    words=words_in(t['page'],new)
    added=[w for w in words if (tuple(w['bbox']),w['text']) not in old]
    if not added: continue
    t['box']=[round(v,2) for v in new]; t['words']=words
    t['missing'],t['dup']=assign(t['cells'],t['words'])
    extended.append(dict(region_id=t['region_id'],page=t['page'],map_box=t['map_box'],box=t['box'],words_added=len(added),text=join(added)[:200]))
json.dump(auto,open(W+'/auto.json','w'),ensure_ascii=False)
json.dump(extended,open(W+'/extended.json','w'),indent=1,ensure_ascii=False)
text=[t for t in auto if not t['image_table']]
for t in text:
    d=f"{W}/pkg/{t['region_id']}"; os.makedirs(d,exist_ok=True)
    draw(dict(t,cells=[]),d+'/page.png',dpi=140)
    pm,_=pm_grid(t['page'],t['box'])
    ext=next((e for e in extended if e['region_id']==t['region_id']),None)
    txt=f"region {t['region_id']} page {t['page']} box(pt) {[round(v,1) for v in t['box']]}"+(f"\nBOX EXTENDED to the ruled frame; the added words are not yet in the docling grid: {ext['text']}" if ext else '')+f"\n== DOCLING grid {t['n_rows']}x{t['n_cols']} header_rows={t['header_rows']} (missing word ids {t['missing']})\n{grid_text(t)}\n"
    if pm:
        pm=fill_holes(pm); m,_=assign(pm,t['words'])
        if {(c['r'],c['c'],c['rs'],c['cs'],c['text']) for c in pm}!={(c['r'],c['c'],c['rs'],c['cs'],c['text']) for c in t['cells']}:
            txt+=f"\n== PYMUPDF grid {shape(pm)[0]}x{shape(pm)[1]} (words missing {len(m)})\n{grid_text(dict(cells=pm))}\n"
        else: txt+="\n== PYMUPDF grid: identical to docling\n"
    open(d+'/info.txt','w').write(txt)
    open(d+'/words.txt','w').write('\n'.join(f"{w['id']} {w['bbox']} {w['text']}" for w in t['words']))
# batches of text tables: balanced by words, page order
tot=sum(len(t['words'])+60 for t in text); N=13; B=[[]]; acc=0
for t in sorted(text,key=lambda t:(t['page'],t['box'][1])):
    B[-1].append(t['region_id']); acc+=len(t['words'])+60
    if acc>=tot*len(B)/N and len(B)<N: B.append([])
json.dump(B,open(W+'/batches.json','w'))
print('text tables',len(text),'extended',[(e['page'],e['region_id'],e['words_added']) for e in extended])
for i,b in enumerate(B): print(i,len(b),b)
