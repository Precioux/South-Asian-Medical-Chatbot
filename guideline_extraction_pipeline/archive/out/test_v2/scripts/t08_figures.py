from lib import *
import os,random
from PIL import Image
figs=[r for r in R if r.get('figure_class') in('flowchart','photo_ecg_clinical','chart')]
fail=[]
for r in figs:
    for k in ('image_png','image_webp'):
        f=r.get(k)
        if not f or not os.path.exists(f) or os.path.getsize(f)==0: fail.append((r['page'],r['region_id'],'missing file',f))
        else:
            try: Image.open(f).verify()
            except Exception as e: fail.append((r['page'],r['region_id'],'unreadable',f))
        if f and str(r['region_id']) not in os.path.basename(f): fail.append((r['page'],r['region_id'],'file name for other region',f))
print('figures',len(figs),'file failures',len(fail),fail[:10])
nm=lambda s:re.sub(r'[^a-z0-9]','',clean(s).lower())
PT=open(f'{V1}/poppler_text.txt',encoding='utf-8').read().split('\f')
tr=[r for r in R if r.get('title_is_real')]
onpage=[];inimg=[];nf=[]
for r in tr:
    p=r['page']; c=nm(r['caption_text'])
    parts=[nm(x) for x in re.split(r';|\n',r['caption_text']) if nm(x)]
    pages={q:nm(PT[q-1]) for q in (p-1,p,p+1) if 1<=q<=474}
    if all(x in pages[p] for x in parts): onpage.append(r)
    elif r['caption_source']=='in_image': inimg.append(r)
    else:
        words=[w for w in re.findall(r'[a-z0-9]+',r['caption_text'].lower()) if len(w)>1]
        frac=sum(w in pages[p] for w in words)/max(1,len(words))
        adj=[q for q in pages if q!=p and all(x in pages[q] for x in parts)]
        nf.append((p,r['region_id'],r['caption_source'],r['caption_text'],round(frac,2),adj,r.get('caption_region_ids')))
print('title_is_real',len(tr),'found in page text',len(onpage),'source in_image not in text layer',len(inimg),'not found',len(nf))
for x in nf: print('   NF',x)
print('caption_source counts',collections.Counter((r.get('caption_source'),bool(r.get('title_is_real'))) for r in figs))
json.dump([(r['page'],r['region_id'],r['caption_text']) for r in inimg],open(f'{T}/t08_inimage_captions.json','w'))
# caption belongs to a caption region on another page?
for r in R:
    for c in r.get('caption_region_ids') or []:
        if ID[c]['page']!=r['page']: print('   caption region on other page',r['page'],r['region_id'],ID[c]['page'],c)
# ocr leakage into answer fields
shown=[]
for r in R:
    for k in ('text','caption_text','text_inside','picture_text'):
        if r.get(k): shown.append((r['page'],r['region_id'],k,nm(r[k])))
    for c in r.get('cells') or []: shown.append((r['page'],r['region_id'],'cell',nm(c['text'])))
leak=[]
by=collections.defaultdict(list)
for s in shown: by[s[0]].append(s)
ocr=[r for r in R if r.get('ocr_text')]
for r in ocr:
    o=nm(r['ocr_text']); p=r['page']; pt=nm(PT[p-1])
    for s in by[p]:
        v=s[3]
        # a shown string that is long, is in the OCR output, and is NOT in the text layer of the page and not marked in_image
        if len(v)>=15 and v in o and v not in pt: leak.append((p,r['region_id'],s[1],s[2],v[:80],ID[s[1]].get('caption_source'),ID[s[1]]['type'],ID[s[1]].get('grid_source')))
print('ocr_text figures',len(ocr),'shown strings found only in OCR',len(leak))
for x in leak: print('   ',x)
print('ocr_verified',collections.Counter((str(r.get('ocr_verified')),r.get('ocr_use')) for r in ocr))
art=[(r['page'],r['region_id'],len(r['ocr_text'])) for r in ocr if re.search(r'<\|[a-z_]+\|>',r['ocr_text'])]
loop=[(r['page'],r['region_id']) for r in ocr if re.search(r'(\b.{4,40}?)(?:\s*\1){7,}',r['ocr_text'],re.S)]
print('ocr model control tokens',art,'ocr repetition loops',loop)
# duplicate_of
for r in R:
    if r.get('duplicate_of') is not None:
        d=ID[r['duplicate_of']]; print('duplicate_of',r['page'],r['region_id'],r['type'],'->',d['page'],d['region_id'],d['type'])
S=random.Random(20261210).sample(figs,20)
json.dump([r['region_id'] for r in S],open(f'{T}/t08_sample20.json','w'))
from PIL import ImageDraw
def tile(r):
    p=r['page']; s=0.75
    pg=DOC[p-1].render(scale=s).to_pil().convert('RGB'); d=ImageDraw.Draw(pg)
    d.rectangle([v*s for v in box(r)],outline=(255,0,0),width=3)
    crop=Image.open(r['image_png']).convert('RGB'); crop.thumbnail((420,pg.height-50))
    t=Image.new('RGB',(pg.width+crop.width+8 if crop.width>0 else pg.width,pg.height+34),'white')
    t.paste(pg,(0,34)); t.paste(crop,(pg.width+8,34))
    d=ImageDraw.Draw(t); d.rectangle([0,0,t.width,33],fill='yellow')
    d.text((2,2),f"p{p} r{r['region_id']} class={r['figure_class']} real={r['title_is_real']} src={r.get('caption_source')} fig_no={r.get('figure_number')}",fill='black')
    d.text((2,17),f"caption: {r.get('caption_text')}"[:140],fill='black')
    T2=Image.new('RGB',(900,t.height),'white'); T2.paste(t,(0,0)); return T2
S=sorted(S,key=lambda r:r['page'])
for k in range(0,20,4):
    ts=[tile(r) for r in S[k:k+4]]
    H=max(t.height for t in ts)
    sh=Image.new('RGB',(1808,2*(H+6)),(0,0,0))
    for j,t in enumerate(ts): sh.paste(t,((j%2)*908,(j//2)*(H+6)))
    sh.save(f'{T}/figs/fig20_{k//4}.png')
