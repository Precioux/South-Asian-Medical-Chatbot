import json,random,collections,textwrap
from PIL import Image,ImageDraw,ImageFont
R=[json.loads(l) for l in open('out/map_filled_v7.jsonl')]
F=[r for r in R if r.get('image_png')]
print(len(F),collections.Counter(r['figure_class'] for r in F),collections.Counter(r['caption_source'] for r in F))
# automatic: caption_region ids valid, caption text present, class in set, image dims
M={r['region_id']:r for r in R}
bad=[]
for r in F:
    if not r['caption_text']: bad.append((r['region_id'],'no caption'))
    for c in r['caption_region_ids'] or []:
        if c not in M: bad.append((r['region_id'],'bad cap id'))
    im=Image.open(r['image_png'])
    if im.width<5 or im.height<5: bad.append((r['region_id'],'tiny img'))
    # box vs image aspect
    ar=(r['r']-r['l'])/max(1e-6,(r['b']-r['t'])); ai=im.width/im.height
    if abs(ar-ai)/ai>0.1: bad.append((r['region_id'],f'aspect box {ar:.2f} img {ai:.2f}'))
print('auto problems',bad)
random.seed(20261209); S=random.sample(F,20)
f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',12)
for k in range(2):
    sh=Image.new('RGB',(1500,1500),'white'); d=ImageDraw.Draw(sh)
    for i,r in enumerate(S[k*10:(k+1)*10]):
        x=(i%5)*300; y=(i//5)*750
        im=Image.open(r['image_webp']).convert('RGB'); im.thumbnail((290,560)); sh.paste(im,(x+4,y+4))
        t=f"{r['region_id']} p{r['page']} {r['figure_class']}\n[{r['caption_source']}] "+(r['caption_text'] or '')
        d.text((x+4,y+570),'\n'.join(textwrap.wrap(t,42)[:9]),fill='black',font=f)
    sh.save(f'out/test_v7/retest/figs/figures_sampleB{k}.png')
print([ (r['region_id'],r['page'],r['figure_class'],r['caption_source'],(r['caption_text'] or '')[:60]) for r in S])
