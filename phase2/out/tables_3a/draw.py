from common import *
from PIL import Image,ImageDraw
D=150; S=D/72
refs={r['rid']:r for r in json.load(open('out/tables_3a/reference_tables.json'))['tables']}
sc=json.load(open('out/tables_3a/scores.json'))
def crop(rid):
    r=regions()[rid]; clip=fitz.Rect(max(0,r['l']-6),max(0,r['t']-6),min(612,r['r']+6),min(792,r['b']+6))
    pm=PDF[r['page']-1].get_pixmap(dpi=D,clip=clip); return Image.frombytes('RGB',(pm.width,pm.height),pm.samples),clip
def ref_panel(rid):
    im,clip=crop(rid); d=ImageDraw.Draw(im); ref=refs[rid]
    if ref['mode']=='geometry':
        for c in ref['cells']:
            b=c['box']; d.rectangle([(b[0]-clip.x0)*S,(b[1]-clip.y0)*S,(b[2]-clip.x0)*S,(b[3]-clip.y0)*S],outline=(0,0,255),width=2)
    else:  # typed reference: draw grid of texts evenly spaced
        W,H=im.size; im=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(im)
        cw,rh=W/ref['ncols'],H/ref['nrows']
        for c in ref['cells']:
            x0,y0=c['c']*cw,c['r']*rh; d.rectangle([x0,y0,x0+c['cs']*cw,y0+c['rs']*rh],outline=(0,0,255),width=2); d.text((x0+3,y0+3),c['text'][:int(cw*c['cs']/6)],fill='black')
    d.text((4,2),'REFERENCE (blue)',fill=(0,0,255)); return im
def tool_panel(rid,tn,variant,acc):
    im,clip=crop(rid); d=ImageDraw.Draw(im); tool=json.load(open(f'out/tables_3a/tool_out/{tn}/{rid}.json')); ref=refs[rid]
    rc={(c['r'],c['c']):norm(c['text']) for c in ref['cells']}; key='text_words' if variant=='b' else 'text_own'
    for c in tool['cells']:
        ok=rc.get((c['r'],c['c']))==norm(c.get(key,'')); b=c['box']
        d.rectangle([(b[0]-clip.x0)*S,(b[1]-clip.y0)*S,(b[2]-clip.x0)*S,(b[3]-clip.y0)*S],outline=(0,170,0) if ok else (220,0,0),width=2)
    d.text((4,2),f'{tn} ({variant}) cell acc {acc:.2f}, {len(tool["cells"])} cells (green=right text at right r,c; red=wrong)',fill=(200,0,0)); return im
for rid in (2303,6815,1031):
    v='a' if refs[rid]['image_table'] else 'b'
    R=[x for x in sc if x['rid']==rid and x['variant']==v]
    best=max(R,key=lambda x:(x['cell_acc'],x['n_tool'])); worst=min([x for x in R if x['n_tool']>0] or R,key=lambda x:x['cell_acc'])
    ps=[ref_panel(rid),tool_panel(rid,best['tool'],v,best['cell_acc']),tool_panel(rid,worst['tool'],v,worst['cell_acc'])]
    W=sum(p.width for p in ps); H=max(p.height for p in ps); M=Image.new('RGB',(W,H),'white'); x=0
    for p in ps: M.paste(p,(x,0)); x+=p.width
    M.save(f'out/tables_3a/figs/{rid}_ref_best_worst.png'); print(rid,'best',best['tool'],round(best['cell_acc'],2),'worst',worst['tool'],round(worst['cell_acc'],2),M.size)
