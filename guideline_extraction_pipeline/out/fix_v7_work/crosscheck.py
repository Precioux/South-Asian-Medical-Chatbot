"""Independent of get_drawings: short dark run under the sign on the rendered page; '_' glyph overstrikes. Also crops."""
import sys,json,collections; sys.path.insert(0,'out/fix_v7_work')
import numpy as np, pymupdf
from PIL import Image, ImageDraw
exec(open('out/fix_v7_work/detect.py').read().split("res=[]")[0])
D=json.load(open(f'{W}/detect.json'))
S=6; hits=[]; over=[]
for p in range(1,len(doc)+1):
    pg=doc[p-1]; L=list(signs(pg))
    if not L: continue
    pm=pg.get_pixmap(matrix=pymupdf.Matrix(S,S),colorspace=pymupdf.csGRAY)
    im=np.frombuffer(pm.samples,np.uint8).reshape(pm.height,pm.stride)[:,:pm.width]
    us=[pymupdf.Rect(c['bbox']) for b in pg.get_text('rawdict')['blocks'] for l in b.get('lines',[]) for s in l['spans'] for c in s['chars'] if c['c']=='_']
    for ch,raw,bb,base,size,font,dr in L:
        if any((u&bb).get_area()>0.3*bb.get_area() for u in us): over.append((p,ch,list(bb)))
        a,b=int(bb.x0*S)+2,int(bb.x1*S)-2
        for yy in range(int((base+0.2)*S),min(pm.height,int((base+0.45*size)*S))):
            row=im[yy]
            if b>a and (row[a:b]<160).mean()>0.9:
                l,r=a,b
                while l>0 and row[l-1]<160: l-=1
                while r<pm.width-1 and row[r]<160: r+=1
                if (r-l)/S<=1.6*bb.width: hits.append((p,ch,[round(v,2) for v in bb],round((r-l)/S/bb.width,2)))
                break
print('render hits',len(hits)); [print('  ',h) for h in hits]
print("'_' overstrikes",over)
key=lambda p,g:(p,round(g[0]),round(g[1]))
a={key(c['page'],c['glyph']) for c in D['cases']}; b={key(h[0],h[2]) for h in hits}
print('drawing only',a-b,'render only',b-a)
json.dump(dict(render_hits=hits,underscore_overstrikes=over),open(f'{W}/crosscheck.json','w'))
todo={}
for c in D['cases']: todo[key(c['page'],c['glyph'])]=(c['page'],c['sign'],c['glyph'])
for h in hits: todo.setdefault(key(h[0],h[2]),(h[0],h[1],h[2]))
tiles=[]
for p,ch,g in sorted(todo.values()):
    r=pymupdf.Rect(g[0]-45,g[1]-6,g[2]+55,g[3]+6)
    pm=doc[p-1].get_pixmap(matrix=pymupdf.Matrix(8,8),clip=r)
    t=Image.frombytes('RGB',(pm.width,pm.height),pm.samples)
    c=Image.new('RGB',(t.width,t.height+24),'white'); c.paste(t,(0,24)); d=ImageDraw.Draw(c); d.text((4,4),f'p{p} text layer {ch}  x={g[0]:.0f} y={g[1]:.0f}',fill='red'); d.rectangle([0,0,c.width-1,c.height-1],outline='gray')
    tiles.append(c)
if tiles:
    w=max(t.width for t in tiles); h=max(t.height for t in tiles); sh=Image.new('RGB',(w*2,h*((len(tiles)+1)//2)),'white')
    for k,t in enumerate(tiles): sh.paste(t,((k%2)*w,(k//2)*h))
    sh.save(f'{W}/figs/cases_zoom.png'); print('tiles',len(tiles),sh.size)
