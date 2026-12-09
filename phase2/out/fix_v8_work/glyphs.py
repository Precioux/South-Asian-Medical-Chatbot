"""Every glyph of a symbol/dingbat font, or private-use code point, in the whole PDF (run from phase2/, senv)."""
import fitz,json,collections
doc=fitz.open('../data/source.pdf')
out=[]
for p in range(len(doc)):
    pg=doc[p]
    for b in pg.get_text('rawdict')['blocks']:
        for l in b.get('lines',[]):
            for s in l['spans']:
                f=s['font']
                for ch in s['chars']:
                    c=ch['c']
                    if c.isspace(): continue
                    if any(k in f.lower() for k in('wingding','symbol','webding','dingbat','marlett')) or 0xE000<=ord(c)<=0xF8FF:
                        out.append(dict(page=p+1,font=f,cp=f'U+{ord(c):04X}',c=c,box=[round(v,2) for v in ch['bbox']]))
json.dump(out,open('out/fix_v8_work/glyphs/all.json','w'),ensure_ascii=False)
G=collections.defaultdict(list)
for g in out: G[(g['font'],g['cp'])].append(g)
from PIL import Image,ImageDraw
rows=[]
for k,v in sorted(G.items()):
    print(k,len(v),'pages',sorted({g['page'] for g in v})[:12])
    ims=[]
    for g in v[:5]:
        b=g['box']; clip=fitz.Rect(b[0]-12,b[1]-2,b[2]+40,b[3]+2)
        pm=doc[g['page']-1].get_pixmap(matrix=fitz.Matrix(6,6),clip=clip)
        ims.append(Image.frombytes('RGB',(pm.width,pm.height),pm.samples))
    rows.append((k,len(v),ims))
H=110
sheet=Image.new('RGB',(2200,H*len(rows)),'white'); d=ImageDraw.Draw(sheet)
for i,(k,n,ims) in enumerate(rows):
    d.text((5,i*H+40),f'{k[0].split("+")[-1]} {k[1]} n={n}',fill='black'); x=230
    for im in ims:
        im.thumbnail((380,H-6)); sheet.paste(im,(x,i*H)); x+=390
    d.line((0,i*H+H-3,2200,i*H+H-3),fill='red')
sheet.save('out/fix_v8_work/glyphs/sheet.png'); print(len(rows),sheet.size)
