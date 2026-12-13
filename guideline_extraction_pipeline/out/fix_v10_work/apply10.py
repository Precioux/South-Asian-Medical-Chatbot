"""map_filled_v5 / tables_v6 / page_text_v10 / guideline_errata_v3 from v4 / v5 / v9 / errata_v2 (run from phase2/, senv).
usage: apply10.py [outdir]   (outdir default 'out'; in 'out' it refuses to overwrite)
1 NFC  2 list-marker glyphs back to the start of the line (word boxes)  3 test-5 cell boxes  4 p438 flowchart order
5 errata v3 (PDF page + printed page columns)  6 table_image paths relative to the output folder"""
import sys,json,csv,os,re,copy,collections,unicodedata,difflib,statistics
sys.path.insert(0,'out/fix_v9_work')
from order_lib import lines_of,printed
import pymupdf as fitz
OUT=sys.argv[1] if len(sys.argv)>1 else 'out'
W='out/fix_v10_work'; LOG=W if OUT=='out' else OUT
FINAL={k:f'{OUT}/{k}' for k in ('map_filled_v5.jsonl','tables_v6.jsonl','page_text_v10.jsonl','guideline_errata_v3.csv')}
if OUT=='out':
    for f in FINAL.values(): assert not os.path.exists(f),'exists: '+f
os.makedirs(OUT,exist_ok=True)
load=lambda p:[json.loads(l) for l in open(p,encoding='utf-8') if l.strip()]
M0=load('out/map_filled_v4.jsonl'); T0=load('out/tables_v5.jsonl'); P0=load('out/page_text_v9.jsonl')
M5={r['region_id']:copy.deepcopy(r) for r in M0}; T6={t['region_id']:copy.deepcopy(t) for t in T0}; P10={r['region_id']:copy.deepcopy(r) for r in P0}
nz=lambda s:re.sub(r'\s+',' ',s or '').strip()
LOGS=collections.defaultdict(list)

# ---- 1. NFC
def walk(o,path=''):
    if isinstance(o,str):
        if unicodedata.normalize('NFC',o)!=o: yield path
    elif isinstance(o,dict):
        for k,v in o.items(): yield from walk(v,path+'.'+k)
    elif isinstance(o,list):
        for k,v in enumerate(o): yield from walk(v,path+f'[{k}]')
def nfc(o):
    if isinstance(o,str): return unicodedata.normalize('NFC',o)
    if isinstance(o,dict): return {k:nfc(v) for k,v in o.items()}
    if isinstance(o,list): return [nfc(v) for v in o]
    return o
for D in (M5,P10,T6):
    for i in list(D):
        bad=list(walk(D[i]))
        if bad:
            for p in bad:
                LOGS['nfc'].append((D[i]['page'],i,p))
            D[i]=nfc(D[i])
for name,D in (('map',M5),('page_text',P10),('tables',T6)):
    assert not [1 for r in D.values() for _ in walk(r)],('non-NFC left',name)

# ---- 2. list-marker glyphs at the end of the stored text, at the start of the line on the page
BUL={'o','-','▪','•','■','➢','●','❖','–'}
def moved_idx(a,b):
    ka=[tuple(x[1:5]) for x in a]; kb=[tuple(x[1:5]) for x in b]
    sm=difflib.SequenceMatcher(None,ka,kb,autojunk=False); keep=set()
    for i,j,n in sm.get_matching_blocks(): keep.update(range(i,i+n))
    return [i for i in range(len(a)) if i not in keep]
def bullets_first(ws):
    """-> reordered word list or None. Only changes the position of the marker glyphs; asserts that every other word keeps its order."""
    if len(ws)<2: return None
    pw=printed(ws)
    if pw==ws: return None
    mi=moved_idx(ws,pw)
    if not mi or not all(ws[i][5] in BUL for i in mi): return None
    ids={id(ws[i]) for i in mi}
    assert [id(w) for w in ws if id(w) not in ids]==[id(w) for w in pw if id(w) not in ids],'non-marker order changed'
    return pw
chg=collections.Counter(); leftover=collections.Counter()
for i,r in M5.items():
    if r.get('words') is not None and r['type'] not in('table','picture','page_background'):
        pw=bullets_first(r['words'])
        if pw is not None:
            old=r['text']; new=' '.join(w[5] for w in pw); wj=nz(' '.join(w[5] for w in r['words'])); r['words']=pw
            if nz(old)==nz(new): how='words only (text already right)'
            elif nz(old)==wj:
                how='text and words'; r['text']=new
                if i in P10: P10[i]['text']=new
            else: how='words only (text differs from words, left unchanged)'
            chg['excluded region' if r['excluded'] else 'region']+=1
            LOGS['bullets'].append((r['page'],i,'region',how,old[:70],new[:70]))
    for c in r.get('cells') or []:
        pw=bullets_first(c['words'])
        if pw is not None:
            old=c['text']; new=nz(' '.join(w[5] for w in pw)); c['words']=pw; c['text']=new
            for tc in T6[i]['cells']:
                if (tc['row'],tc['col'])==(c['row'],c['col']): tc['text']=new
            chg['cell']+=1; LOGS['bullets'].append((r['page'],i,f"cell {c['row']},{c['col']}",'text and words',old[:70],new[:70]))
# anything still out of printed order (not a bullet): count for the report
for r in M5.values():
    for ws in [r.get('words') or []]+[c['words'] for c in r.get('cells') or []]:
        if len(ws)>1 and printed(ws)!=ws: leftover['excluded' if r['excluded'] else 'not excluded']+=1

# ---- 3. cell boxes (test 5)
def setbox(rid,row,col,box):
    box=[round(v,2) for v in box]
    for D in (M5,T6):
        for c in D[rid]['cells']:
            if (c['row'],c['col'])==(row,col): c['box']=box
    LOGS['boxes'].append((M5[rid]['page'],rid,f'r{row}c{col}',box))
def cellbox(rid,row,col): return [c for c in M5[rid]['cells'] if (c['row'],c['col'])==(row,col)][0]['box']
# 5837 p287: the "1" of rows 11 and 12 is printed half a line below its row (paired by order): boxes follow the words
b=cellbox(5837,11,1); setbox(5837,11,1,[b[0],b[1],b[2],724.3])
b=cellbox(5837,12,1); setbox(5837,12,1,[b[0],724.3,b[2],b[3]])
# 6043 p297 row 5: the text of cell 0 runs past its box ("Dobutamine or Dopamine:") up to where cell 1 starts
c0=[c for c in M5[6043]['cells'] if (c['row'],c['col'])==(5,0)][0]; c1=[c for c in M5[6043]['cells'] if (c['row'],c['col'])==(5,1)][0]
edge=round((max(w[3] for w in c0['words'])+min(w[1] for w in c1['words']))/2,2)
b=c0['box']; setbox(6043,5,0,[b[0],b[1],edge,b[3]]); b=c1['box']; setbox(6043,5,1,[edge,b[1],b[2],b[3]])
# 6871 p341: the clipped glyph "n" of the header "Ons et of actio(n)" lies below the header row; not part of any cell text -> words_outside_cells
r=M5[6871]; c=[c for c in r['cells'] if (c['row'],c['col'])==(1,1)][0]
stray=[w for w in c['words'] if w[5]=='n']; assert len(stray)==1 and 'n' not in c['text'].split()
c['words']=[w for w in c['words'] if w is not stray[0]]; r['words_outside_cells']=(r.get('words_outside_cells') or [])+stray
LOGS['boxes'].append((341,6871,'r1c1','stray glyph "n" moved to words_outside_cells (clipped glyph of the header "Ons et of actio", print shows none)'))
c1=[c for c in M5[6871]['cells'] if (c['row'],c['col'])==(1,1)][0]; b=c1['box']
setbox(6871,1,1,[b[0],142.4,b[2],b[3]])      # below the clipped glyph "n" (y 128.8-142.1) so the box holds only "1-2 min"
# legacy words_inside of tables: same text as the cell words (^ marks of powers of ten, e.g. 10^9 on p282)
wi_fixed=[]
for i,r in M5.items():
    if r['type']!='table' or not isinstance(r.get('words_inside'),dict): continue
    cw={tuple(round(v,2) for v in w[1:5]):w[5] for c in r['cells'] for w in c['words']}
    for D in (M5,T6,P10):
        if i not in D or not isinstance(D[i].get('words_inside'),dict): continue
        for w in D[i]['words_inside']['words']:
            t=cw.get(tuple(round(w[k],2) for k in ('x0','y0','x1','y1')))
            if t is not None and t!=w['text'] and t.replace('^','')==w['text']: wi_fixed.append((r['page'],i,w['text'],t)); w['text']=t
LOGS['words_inside']=wi_fixed
# 5363 p266 (Khmer): overlapping cell boxes in column 2 -> shared boundary at the middle of the overlap; grid box covers every cell
cells=sorted([c for c in M5[5363]['cells']],key=lambda c:(c['col'],c['row'])); n=0
for a,b2 in zip(cells,cells[1:]):
    if a['col']==b2['col'] and a['col_span']==1 and b2['col_span']==1 and a['box'][3]>b2['box'][1]+1e-6:
        mid=round((a['box'][3]+b2['box'][1])/2,2); ba=list(a['box']); bb=list(b2['box']); ba[3]=mid; bb[1]=mid
        setbox(5363,a['row'],a['col'],ba); setbox(5363,b2['row'],b2['col'],bb); n+=1
gb=[min(c['box'][0] for c in M5[5363]['cells']),min(c['box'][1] for c in M5[5363]['cells']),max(c['box'][2] for c in M5[5363]['cells']),max(c['box'][3] for c in M5[5363]['cells'])]
old=M5[5363]['grid_box']; new=[round(min(old[0],gb[0]),2),round(min(old[1],gb[1]),2),round(max(old[2],gb[2]),2),round(max(old[3],gb[3]),2)]
M5[5363]['grid_box']=new; T6[5363]['box']=new; LOGS['boxes'].append((266,5363,'grid_box',f'{old} -> {new}; {n} overlaps resolved'))

# ---- 4. p438 flowchart order (page image checked): YES, NO, left box, right box, Multiple relapses, ...
SEQ=[8695,8696,8698,8700,8697,8699,8701,8702,8703,8704,8705,8706,8707]
slots=sorted(M5[i]['order'] for i in SEQ); assert slots==list(range(slots[0],slots[0]+len(SEQ)))
before={i:M5[i]['order'] for i in SEQ}
for i,o in zip(SEQ,slots):
    M5[i]['order']=o
    if i in T6: T6[i]['order']=o
reg=sorted([r for r in M5.values() if r['page']==438],key=lambda r:r['order'])
for k,r in enumerate([r for r in reg if r['region_id'] in P10]): P10[r['region_id']]['order']=k
LOGS['order438']=[(i,before[i],M5[i]['order']) for i in SEQ]

# ---- text_inside of figures follows the (possibly changed) child texts
FIGS={o['region_id']:o for o in load('out/figures_v1.jsonl')}
ti=[]
for i,o in FIGS.items():
    ids=o.get('text_inside_region_ids') or []
    if not ids or not M5[i].get('text_inside'): continue
    new='\n'.join(M5[c]['text'] for c in sorted(ids,key=lambda c:M5[c]['order']))
    if new!=M5[i]['text_inside']:
        ti.append((M5[i]['page'],i)); M5[i]['text_inside']=new
        if i in P10 and 'text_inside' in P10[i]: P10[i]['text_inside']=new
LOGS['text_inside']=ti

# ---- 6. table_image relative to the output folder; picture of the table
IMGDIR=f'{OUT}/tables_v5_images'; os.makedirs(IMGDIR,exist_ok=True)
PDF=fitz.open('../data/source.pdf')
def render(rid):
    r=M5[rid]; gb=r['grid_box']; bx=[min(gb[0],r['l']),min(gb[1],r['t']),max(gb[2],r['r']),max(gb[3],r['b'])]
    pg=PDF[r['page']-1]; clip=fitz.Rect(bx[0]-12,bx[1]-12,bx[2]+12,bx[3]+12)&pg.rect; z=min(2400/clip.width,2400/clip.height,5)
    pm=pg.get_pixmap(matrix=fitz.Matrix(z,z),clip=clip)
    from PIL import Image
    Image.frombytes('RGB',(pm.width,pm.height),pm.samples).save(f'{IMGDIR}/{rid}.png')
for D in (M5,T6):
    for rid,r in D.items():
        if r.get('table_image'):
            r['table_image']=f'tables_v5_images/{rid}.png'
for rid,r in M5.items():
    if r.get('table_image'):
        if OUT=='out': assert os.path.exists(f'out/tables_v5_images/{rid}.png')
        else: render(rid)

# ---- write
srt=lambda D:sorted(D.values(),key=lambda r:(r['page'],r['order']))
def dump(path,rows,src):
    first=open(src,encoding='utf-8').readline()
    sep=(', ',': ') if first.startswith('{"') and '": ' in first[:60] else (',',':')
    open(path,'w',encoding='utf-8').write(''.join(json.dumps(r,ensure_ascii=False,separators=sep)+'\n' for r in rows))
dump(FINAL['page_text_v10.jsonl'],srt(P10),'out/page_text_v9.jsonl')
dump(FINAL['tables_v6.jsonl'],[T6[t['region_id']] for t in T0],'out/tables_v5.jsonl')
dump(FINAL['map_filled_v5.jsonl'],srt(M5),'out/map_filled_v4.jsonl')

# ---- 5. errata v3: `page` = PDF page, new column printed_page (PDF - 13); rows with a table id are checked against the map page
rows=list(csv.DictReader(open('out/guideline_errata_v2.csv',encoding='utf-8')))
fixed=[]
def printed_of(p):
    p=p.strip()
    if re.fullmatch(r'\d+',p): return str(int(p)-13) if int(p)>13 else ''
    m=re.fullmatch(r'(\d+)-(\d+)',p)
    return f'{int(m.group(1))-13}-{int(m.group(2))-13}' if m else ''
for r in rows:
    m=re.search(r'table (\d{3,4})',r['table_or_text'])
    if m and int(m.group(1)) in M5:
        pg=M5[int(m.group(1))]['page']
        if r['page'].strip()!=str(pg) and not re.fullmatch(r'\d+-\d+',r['page'].strip()):
            fixed.append((r['page'],str(pg),r['table_or_text'])); r['page']=str(pg)
H=['page','printed_page','table_or_text','printed','conflicts_with','kept_as_printed','status']
with open(FINAL['guideline_errata_v3.csv'],'w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(H)
    for r in rows: w.writerow([r['page'],printed_of(r['page']),r['table_or_text'],r['printed'],r['conflicts_with'],r['kept_as_printed'],r.get('status','')])
LOGS['errata']=fixed

# ---- checks (Rules A and B) and word accounting
for name,A,B in (('page_text',{r['region_id']:r for r in P0},P10),('tables',{r['region_id']:r for r in T0},T6),('map',{r['region_id']:r for r in M0},M5)):
    assert set(A)==set(B)
    for i,a in A.items():
        b=B[i]
        for f in ('page','l','t','r','b','region_id','docling_ref','parent_id','caption_of','type','continues_from'): assert a.get(f)==b.get(f),(name,i,f)
        assert set(a)<=set(b),(name,i,set(a)-set(b))
    for i,b in B.items():
        for f in ('parent_id','caption_of','continues_from','continues_to','in_table','split_from','words_partly_in_table','duplicate_of'):
            if b.get(f) is not None: assert b[f] in M5,(name,i,f)
    print(name,len(A),'->',len(B),{f:(sum(a.get(f) is not None for a in A.values()),sum(b.get(f) is not None for b in B.values())) for f in ('parent_id','caption_of','continues_from','docling_ref')})
def placed(D,norm=False):
    c=collections.Counter()
    for r in D.values():
        for w in (r.get('words') or [])+(r.get('words_outside_cells') or []): c[(w[0],tuple(w[1:5]),unicodedata.normalize('NFC',w[5]))]+=1
        for cl in r.get('cells') or []:
            for w in cl['words']: c[(w[0],tuple(w[1:5]),unicodedata.normalize('NFC',w[5]))]+=1
    return c
a=placed({r['region_id']:r for r in M0}); b=placed(M5)
print('words',sum(a.values()),'->',sum(b.values()),'missing',sum((a-b).values()),'extra',sum((b-a).values())); assert a==b
for i,t in T6.items(): assert [(c['row'],c['col'],c['text'],c['box']) for c in t['cells']]==[(c['row'],c['col'],c['text'],c['box']) for c in M5[i]['cells']],i
for i,p in P10.items():
    if M5[i]['type'] not in('table','picture','page_background') and p.get('text') is not None: assert nz(p['text'])==nz(M5[i]['text']),('page_text vs map',i)
# every word of a cell inside its box (centre), for the cells touched here
for rid in (5837,6043,6871,5363):
    bad=[(c['row'],c['col'],w[5]) for c in M5[rid]['cells'] if c['box'] for w in c['words'] if not (c['box'][0]-0.5<=(w[1]+w[3])/2<=c['box'][2]+0.5 and c['box'][1]-0.5<=(w[2]+w[4])/2<=c['box'][3]+0.5)]
    print('cells of',rid,'with a word centre outside the box:',bad)
def wcsv(n,h,rows_):
    with open(f'{LOG}/{n}','w',newline='',encoding='utf-8') as f: w=csv.writer(f); w.writerow(h); w.writerows(rows_)
wcsv('changes10_nfc.csv',['page','region_id','field'],LOGS['nfc'])
wcsv('changes10_bullets.csv',['page','region_id','where','how','before','after'],LOGS['bullets'])
wcsv('changes10_boxes.csv',['page','region_id','cell','new'],LOGS['boxes'])
wcsv('changes10_words_inside.csv',['page','region_id','before','after'],LOGS['words_inside'])
wcsv('changes10_order438.csv',['region_id','order_before','order_after'],LOGS['order438'])
wcsv('changes10_errata_pages.csv',['page_before','page_after','row'],LOGS['errata'])
print('nfc strings fixed',len(LOGS['nfc']),'| marker moves',dict(chg),'| containers still out of printed order (not markers)',dict(leftover),'| text_inside rebuilt',LOGS['text_inside'])
print('words_inside texts fixed',len(LOGS['words_inside']))
print('errata page corrections',LOGS['errata'])
