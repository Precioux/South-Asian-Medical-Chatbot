"""Accuracy sample of chunks_v3_256.jsonl (same method as ../../../out/accuracy_sample). Run from phase2/ with senv python.
 python out/accuracy_sample_v3/build_sample_v3.py   -> sample.json, review.csv (empty), cards/<id>.png, batches/{pass1,pass2}_batch_XX.json
Draw: random.Random(SEED).sample(sorted ids of the stratum, n), strata in order table, body_text, flowchart, figure, image."""
import json,os,random,re,csv,sys,hashlib,collections
import matplotlib; from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.join(HERE,'..','..')); PH=os.getcwd(); ML=os.path.dirname(PH)
SEED=20261208; SIZES=collections.OrderedDict([('table',27),('body_text',27),('flowchart',17),('figure',16),('image',13)])
CH='out/chunks_v3_256.jsonl'; OUTD='out/accuracy_sample_v3'
load=lambda p:[json.loads(l) for l in open(p,encoding='utf-8') if l.strip()]
C=load(CH); T={r['region_id']:r for r in load('out/tables_v6.jsonl')}
def stratum(c):
    if c['type']=='text': return 'body_text'
    if c['type']=='figure': return 'flowchart' if 'figure_class:flowchart' in c['flags'] else 'figure'
    t=T[c['table_id']]
    return 'image' if (t['grid_source']=='image_table' or c['show_image_only']) else 'table'
for c in C: c['stratum']=stratum(c)
pop=collections.Counter(c['stratum'] for c in C)
rng=random.Random(SEED); chosen=[]; taken={}
for s,n in SIZES.items():
    ids=sorted(c['chunk_id'] for c in C if c['stratum']==s); k=min(n,len(ids)); taken[s]=k
    chosen+=rng.sample(ids,k)
idx={c['chunk_id']:i for i,c in enumerate(C)}; byid={c['chunk_id']:c for c in C}
# ---------------- cards
FD=os.path.join(os.path.dirname(matplotlib.__file__),'mpl-data','fonts','ttf')
font=lambda s,b=False:ImageFont.truetype(os.path.join(FD,'DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf'),s)
F_TXT,F_SM,F_B=font(17),font(15),font(16,True); LEFT_W,RIGHT_W,PAD=1000,1100,18
def wrap(d,s,f,width):
    lines=[]
    for para in s.split('\n'):
        if not para: lines.append(''); continue
        cur=''
        for w in re.split(r'(\s+)',para):
            tr=cur+w
            if d.textlength(tr,font=f)<=width or not cur:
                while d.textlength(tr,font=f)>width and len(tr)>1:
                    cut=len(tr)
                    while cut>1 and d.textlength(tr[:cut],font=f)>width: cut-=1
                    lines.append(tr[:cut]); tr=tr[cut:]
                cur=tr
            else: lines.append(cur.rstrip()); cur=w.lstrip()
        lines.append(cur.rstrip())
    return lines
def render_right(text,width):
    sc=ImageDraw.Draw(Image.new('RGB',(10,10))); lh=22; items=[]
    for ln in text.split('\n'):
        if ln.strip().startswith('|'):
            if re.fullmatch(r'\s*\|[\s|:-]*\|\s*',ln):
                if items and items[-1][0]=='table': items[-1][1].append(None)
                continue
            cells=[x.strip() for x in ln.strip().strip('|').split('|')]
            if items and items[-1][0]=='table': items[-1][1].append(cells)
            else: items.append(('table',[cells]))
        else: items.append(('text',ln))
    parts=[]
    for kind,v in items:
        if kind=='text':
            ls=wrap(sc,v,F_TXT,width); parts.append((lh*len(ls),lambda d,y,ls=ls:[d.text((0,y+i*lh),s,font=F_TXT,fill='black') for i,s in enumerate(ls)])); continue
        rows=v; ncol=max(len(r) for r in rows if r)
        lens=[min(max(max((len(re.sub(r'<br\s*/?>','\n',r[j]).split('\n')[0]) if j<len(r) else 0) for r in rows if r),4),40) for j in range(ncol)]
        colw=[max(60,int(width*l/sum(lens))) for l in lens]; scl=width/sum(colw); colw=[int(w*scl) for w in colw]; laid=[]
        for r in rows:
            if r is None: laid.append(None); continue
            cl=[wrap(sc,re.sub(r'<br\s*/?>','\n',r[j]) if j<len(r) else '',F_SM,colw[j]-8) for j in range(ncol)]
            laid.append((r,cl,max(len(x) for x in cl)*19+8,len(r)))
        h=sum(x[2] for x in laid if x)+4
        def dt(d,y0,laid=laid,colw=colw,ncol=ncol):
            y=y0
            for i,x in enumerate(laid):
                if x is None: d.line([(0,y),(sum(colw),y)],fill='black',width=3); continue
                r,cl,rh,n=x; xx=0
                for j in range(ncol):
                    d.rectangle([xx,y,xx+colw[j],y+rh],outline='#555',fill='#ffe0e0' if j>=n else ('#eef3ff' if i==0 else 'white'))
                    for k,s in enumerate(cl[j]): d.text((xx+4,y+4+k*19),s,font=F_SM,fill='black')
                    xx+=colw[j]
                y+=rh
        parts.append((h+6,dt))
    H=sum(p[0] for p in parts)+10; im=Image.new('RGB',(width,max(H,40)),'white'); d=ImageDraw.Draw(im); y=0
    for h,fn in parts: fn(d,y); y+=h
    return im
import pymupdf; DOC=pymupdf.open(os.path.join(ML,'data','source.pdf'))
def page_crop(p,boxes):
    im=Image.open(os.path.join(ML,'pages',f'page_{p:04d}.png')).convert('RGB'); W=DOC[p-1].rect.width; s=im.width/W
    x0=min(min(b[0] for b in boxes),20); x1=max(max(b[2] for b in boxes),W-20)
    y0=min(b[1] for b in boxes)-30; y1=max(b[3] for b in boxes)+30
    return im.crop((int(max(0,x0*s)),int(max(0,y0*s)),int(min(im.width,x1*s)),int(min(im.height,y1*s))))
def page_boxes(c):
    d=collections.defaultdict(list)
    for r in c['regions']:
        if not r.get('overlap_only'): d[r['page']].append(r['box'])
    return d
def shown_image(c):
    ip=c.get('image_path')
    return Image.open(os.path.join(PH,'out',ip)).convert('RGB') if ip and os.path.exists(os.path.join(PH,'out',ip)) else None
def card(c,path):
    sc=ImageDraw.Draw(Image.new('RGB',(10,10)))
    head=[f"{c['chunk_id']}   stratum: {c['stratum']}   type: {c['type']}   verified: {c['verified']}   show_image_only: {c['show_image_only']}",
          f"PDF pages {c['pdf_pages']}   printed pages {c['printed_pages']}   tokens {c['tokens']}   section: {c['section']}"]
    hl=[l for h in head for l in wrap(sc,h,F_B,LEFT_W+RIGHT_W+PAD)]
    left=[]
    for p,bx in sorted(page_boxes(c).items())[:3]:
        im=page_crop(p,bx); k=min(1.0,(LEFT_W-2)/im.width); left.append((f"PDF p{p} (printed {p-13}) - crop of this chunk's regions",im.resize((max(1,int(im.width*k)),max(1,int(im.height*k))))))
    lh=sum(24+i.height+12 for _,i in left)
    right=render_right(c['text'],RIGHT_W); simg=shown_image(c)
    if simg is not None:
        k=min(1.0,(RIGHT_W-2)/simg.width,900/simg.height); simg=simg.resize((max(1,int(simg.width*k)),max(1,int(simg.height*k))))
    top=26*len(hl)+16; W=LEFT_W+RIGHT_W+3*PAD; rh=right.height+30+((simg.height+40) if simg else 0)
    Hh=top+max(lh,rh)+PAD; out=Image.new('RGB',(W,Hh),'white'); d=ImageDraw.Draw(out)
    d.rectangle([0,0,W,top-6],fill='#f2f2f2')
    for i,l in enumerate(hl): d.text((PAD,6+i*26),l,font=F_B,fill='black')
    y=top
    for cap,im in left:
        d.text((PAD,y),cap,font=F_SM,fill='#333'); y+=24; out.paste(im,(PAD,y)); d.rectangle([PAD-1,y-1,PAD+im.width,y+im.height],outline='#999'); y+=im.height+12
    x=LEFT_W+2*PAD; d.line([(x-PAD//2,top),(x-PAD//2,Hh)],fill='#bbb',width=2)
    d.text((x,top),'what the app SHOWS for this chunk: text below (table lines drawn as a grid; <br> = line break) and the image, if any',font=F_SM,fill='#333')
    out.paste(right,(x,top+28))
    if simg is not None:
        yy=top+28+right.height+10; d.text((x,yy),'image shown with the chunk:',font=F_SM,fill='#333'); out.paste(simg,(x,yy+22)); d.rectangle([x-1,yy+21,x+simg.width,yy+22+simg.height],outline='#999')
    out.save(path,optimize=True)
if __name__=='__main__':
    for f in ('sample.json','review.csv'): assert not os.path.exists(f'{OUTD}/{f}') or '--force' in sys.argv,f
    os.makedirs(f'{OUTD}/cards',exist_ok=True); os.makedirs(f'{OUTD}/batches',exist_ok=True)
    rows=[]; items=[]
    for cid in chosen:
        c=byid[cid]; card(c,f'{OUTD}/cards/{cid}.png')
        i=idx[cid]; nb=lambda j:(C[j]['chunk_id'],C[j]['text'][:600]) if 0<=j<len(C) else None
        boxes=[{'page':p,'bbox_pt_topleft':[round(min(b[0] for b in bx),1),round(min(b[1] for b in bx),1),round(max(b[2] for b in bx),1),round(max(b[3] for b in bx),1)]} for p,bx in sorted(page_boxes(c).items())]
        items.append(dict(chunk_id=cid,stratum=c['stratum'],type=c['type'],section=c['section'],pdf_pages=c['pdf_pages'],printed_pages=c['printed_pages'],
            locate_hint_crop_boxes_pt=boxes,text_shown=c['text'],image_shown=(('out/'+c['image_path']) if c.get('image_path') and os.path.exists('out/'+c['image_path']) else None),
            show_image_only=c['show_image_only'],part=c['parts'],previous_chunk=nb(i-1),next_chunk=nb(i+1)))
        rows.append(dict(chunk_id=cid,stratum=c['stratum'],pdf_pages=';'.join(map(str,c['pdf_pages'])),printed_pages=';'.join(map(str,c['printed_pages'])),verdict='',severity='',error_type='',note='',reviewer=''))
    json.dump(dict(seed=SEED,chunks_file=CH,chunks_file_sha256=hashlib.sha256(open(CH,'rb').read()).hexdigest(),n_chunks=len(C),population_sizes=dict(pop),target_sizes=dict(SIZES),sample_sizes=taken,
        strata_definition=dict(image='table chunks whose table grid_source is image_table, or show_image_only tables',table='other table chunks (docling / reference grids)',body_text='text chunks',flowchart='figure chunks of figure_class flowchart',figure='other figure chunks'),
        chunk_ids=chosen),open(f'{OUTD}/sample.json','w'),indent=1)
    with open(f'{OUTD}/review.csv','w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    # pass1: 10 batches by stratum-mixed order; pass2: same cards shuffled into different batches
    ids=chosen[:]; r1=random.Random(SEED+1); r2=random.Random(SEED+2); a=ids[:]; r1.shuffle(a); b=ids[:]; r2.shuffle(b)
    it={x['chunk_id']:x for x in items}
    for tag,L in(('pass1',a),('pass2',b)):
        for k in range(0,len(L),10): json.dump([it[x] for x in L[k:k+10]],open(f'{OUTD}/batches/{tag}_batch_{k//10:02d}.json','w'),ensure_ascii=False,indent=1)
    print('population',dict(pop),'sample',taken,len(chosen))
