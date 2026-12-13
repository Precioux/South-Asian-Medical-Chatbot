"""Step 3a-3: parse PaddleOCR-VL / MinerU output, score (a) own text and (b) text-layer words, compare with the 3a-2 tool outputs.
Neither model returns cell boxes, so (b) cannot map boxes: each text-layer word is aligned to a model cell by token text,
ties by position (see align()). Run from phase2/ with senv python."""
import sys,json,re,os,html,difflib,collections,statistics
sys.path.insert(0,'out/tables_3a')
from common import table_words,norm
from score import score,nums
from html.parser import HTMLParser
D='out/tables_3a3'
refs={t['rid']:t for t in json.load(open('out/tables_3a/reference_tables.json'))['tables']}
IMAGE=[r for r,t in refs.items() if t['image_table'] and r!=6815]; TEXT=[r for r in refs if r not in IMAGE]
LATEX={r'\leq':'≤',r'\le':'≤',r'\geq':'≥',r'\ge':'≥',r'\times':'×',r'\mu':'μ',r'\beta':'β',r'\uparrow':'↑',r'\downarrow':'↓',r'\pm':'±',r'\rightarrow':'→',r'\sim':'∼',r'\approx':'≈',r'\circ':'o',r'\%':'%',r'\bullet':'•',r'\alpha':'α',r'\cdot':'·',r'\div':'÷',r'\,':' ',r'\ ':' '}
def delatex(s):
    def conv(m):
        x=m.group(1) or m.group(2) or m.group(3) or ''
        x=re.sub(r'\\(?:text|mathrm|textbf|mathbf|textit|mathit)\s*\{([^{}]*)\}',r'\1',x)
        for k in sorted(LATEX,key=len,reverse=True): x=x.replace(k,LATEX[k])
        x=re.sub(r'([\^_])\s*\{([^{}]*)\}',r'\1\2',x)
        return x.replace('{','').replace('}','').strip()
    return re.sub(r'\\\((.*?)\\\)|\\\[(.*?)\\\]|\$([^$]+)\$',conv,s)
class P(HTMLParser):
    def __init__(s): super().__init__(convert_charrefs=True); s.tables=[]; s.cell=None; s.row=-1; s.marks=0
    def handle_starttag(s,tag,a):
        a=dict(a)
        if tag=='table': s.tables.append(dict(cells=[],occ=set())); s.row=-1
        elif tag=='tr' and s.tables: s.row+=1; s.col=0
        elif tag in('td','th') and s.tables:
            T=s.tables[-1]
            while (s.row,s.col) in T['occ']: s.col+=1
            rs=int(a.get('rowspan') or 1); cs=int(a.get('colspan') or 1)
            T['occ']|={(s.row+i,s.col+j) for i in range(rs) for j in range(cs)}
            s.cell=dict(r=s.row,c=s.col,rs=rs,cs=cs,t=''); T['cells'].append(s.cell); s.col+=cs
            s.marks+=tag=='th'
        elif s.cell is not None and tag in('sup','sub'): s.cell['t']+='^' if tag=='sup' else '_'
        elif s.cell is not None and tag in('br','p','li'): s.cell['t']+=' '
    def handle_endtag(s,tag):
        if tag in('td','th'): s.cell=None
    def handle_data(s,d):
        if s.cell is not None: s.cell['t']+=d
def parse(model,rid):
    j=json.load(open(f'{D}/raw/{model}/{rid}.json'))
    src=(j.get('markdown') if model=='paddleocr_vl' else j.get('raw'))
    src=src if isinstance(src,str) else json.dumps(src,ensure_ascii=False)
    p=P(); p.feed(src or '')
    if not p.tables: return [],j['runtime_s'],src,0
    T=max(p.tables,key=lambda t:len(t['cells']))
    cells=[dict(r=c['r'],c=c['c'],rs=c['rs'],cs=c['cs'],box=None,text_own=norm(delatex(c['t'].replace('\\n',' ')))) for c in T['cells']]
    return cells,j['runtime_s'],src,p.marks
key=lambda s: re.sub(r'[^\w%<>≤≥.,/+-]','',s.replace('^','').replace('_','').replace('–','-').replace('—','-')).lower().strip('.,')
def align(cells,words):
    """text-layer word -> model cell: (1) tokens occurring once on both sides are anchors; (2) other matching tokens go to the
    candidate cell nearest its expected position (anchors of the cell, else of its column x / row y); (3) unmatched words go to
    the cell of the nearest placed word."""
    left=[collections.Counter(key(t) for t in c['text_own'].split() if key(t)) for c in cells]
    wk=[key(w['text']) for w in words]; ctr=[((w['bbox'][0]+w['bbox'][2])/2,(w['bbox'][1]+w['bbox'][3])/2) for w in words]
    where={}
    def put(i,k): where[i]=k; left[k][wk[i]]-=1
    nw=collections.Counter(wk)
    for i,t in enumerate(wk):
        cand=[k for k in range(len(cells)) if left[k][t]>0]
        if t and nw[t]==1 and len(cand)==1 and left[cand[0]][t]==1: put(i,cand[0])
    med=lambda v: statistics.median(v) if v else None
    def expect(k):
        c=cells[k]; own=[ctr[i] for i,x in where.items() if x==k]
        col=[ctr[i][0] for i,x in where.items() if cells[x]['c']==c['c']]; row=[ctr[i][1] for i,x in where.items() if cells[x]['r']==c['r']]
        return (med([p[0] for p in own]) or med(col), med([p[1] for p in own]) or med(row))
    changed=True
    while changed:
        changed=False; best=None; E={k:expect(k) for k in range(len(cells))}
        for i,t in enumerate(wk):
            if i in where or not t: continue
            for k in range(len(cells)):
                if left[k][t]>0:
                    x,y=E[k]; d=(abs(ctr[i][0]-x) if x is not None else 400)+3*(abs(ctr[i][1]-y) if y is not None else 400)
                    if best is None or d<best[0]: best=(d,i,k)
        if best: put(best[1],best[2]); changed=True
    placed=list(where)
    for i in range(len(words)):
        if i not in where and placed:
            j=min(placed,key=lambda j:abs(ctr[i][0]-ctr[j][0])+4*abs(ctr[i][1]-ctr[j][1])); where[i]=where[j]
    for k,c in enumerate(cells):
        ws=sorted((words[i] for i,x in where.items() if x==k),key=lambda w:(round(w['bbox'][1]/3),w['bbox'][0]))
        c['text_words']=norm(' '.join(w['text'] for w in ws))
loose=lambda s: re.sub(r'[\s^_•▪]','',s.replace('–','-').replace('—','-').replace('−','-'))
def one(ref,cells,rt,variant):
    s=score(ref,dict(cells=cells,runtime_s=rt),variant)
    tc={(c['r'],c['c']):c for c in cells}; k='text_words' if variant=='b' else 'text_own'
    s['loose_acc']=sum((c['r'],c['c']) in tc and loose(tc[(c['r'],c['c'])].get(k,''))==loose(c['text']) for c in ref['cells'])/len(ref['cells'])
    return s
def number_changes(ref,cells):
    """reference cells whose numbers the model really changed: table-level multisets differ; model cell = most similar text."""
    R=collections.Counter(n for c in ref['cells'] for n in nums(c['text'])); M=collections.Counter(n for c in cells for n in nums(c['text_own']))
    miss,extra=R-M,M-R; out=[]
    if not cells: return out,miss,extra
    for c in ref['cells']:
        if not c['text']: continue
        best=max(cells,key=lambda x:(difflib.SequenceMatcher(None,loose(c['text']),loose(x['text_own'])).ratio(),(x['r'],x['c'])==(c['r'],c['c'])))
        rn,mn=collections.Counter(nums(c['text'])),collections.Counter(nums(best['text_own']))
        a=[n for n in (rn-mn) if n in miss]; b=[n for n in (mn-rn) if n in extra]
        if a or b: out.append(dict(rid=ref['rid'],page=ref['page'],cell=[c['r'],c['c']],ref=c['text'],model=best['text_own'],ref_numbers=sorted((rn-mn).elements()),model_numbers=sorted((mn-rn).elements())))
    return out,miss,extra
def main():
    res=[]; changes={}; marks={}
    for tn in ('docling','pymupdf_lines','camelot_lattice','camelot_stream'):
        for rid,ref in refs.items():
            j=json.load(open(f'out/tables_3a2/tool_out/{tn}/{rid}.json')); cells=j['cells']
            if rid in IMAGE:                       # no text layer: score the tool's own text
                res.append(dict(tool=tn,rid=rid,v='a',**one(ref,cells,j['runtime_s'],'a')))
            else: res.append(dict(tool=tn,rid=rid,v='b',**one(ref,cells,j['runtime_s'],'b')))
    for m in [m for m in ('paddleocr_vl','mineru25') if len(os.listdir(f'{D}/raw/{m}') if os.path.isdir(f'{D}/raw/{m}') else [])==25]:
        os.makedirs(f'{D}/tool_out/{m}',exist_ok=True); changes[m]=[]; marks[m]=0
        for rid,ref in refs.items():
            cells,rt,src,th=parse(m,rid); marks[m]+=th
            words=table_words(rid) if rid in TEXT else []
            if rid in TEXT: align(cells,words)
            json.dump(dict(rid=rid,tool=m,runtime_s=rt,cells=cells),open(f'{D}/tool_out/{m}/{rid}.json','w'),ensure_ascii=False)
            res.append(dict(tool=m,rid=rid,v='a',**one(ref,cells,rt,'a')))
            if rid in TEXT: res.append(dict(tool=m,rid=rid,v='b',**one(ref,cells,rt,'b')))
            ch,miss,extra=number_changes(ref,cells); changes[m]+=ch
            res[-1 if rid not in TEXT else -2].update(num_missing_total=sum(miss.values()),num_extra_total=sum(extra.values()))
    json.dump(res,open(f'{D}/scores.json','w'),indent=1); json.dump(changes,open(f'{D}/number_changes.json','w'),indent=1,ensure_ascii=False)
    def row(tn,v,rids):
        R=[r for r in res if r['tool']==tn and r['v']==v and r['rid'] in rids]
        if not R: return None
        H=[r['header_ok'] for r in R if r['header_ok'] is not None]
        return [f"{sum(r['cell_acc'] for r in R)/len(R):.3f}",f"{sum(r['loose_acc'] for r in R)/len(R):.3f}",f"{sum(r['table_exact'] for r in R)}/{len(R)}",f"{sum(H)}/{len(H)}",
                str(sum(r['rows_ok'] for r in R)),str(sum(r['cols_ok'] for r in R)),str(sum(r['spans_ok'] for r in R)),
                str(sum(r.get('num_changed',0) for r in R)),str(sum(r['num_missing'] for r in R)),str(sum(r['num_misplaced'] for r in R)),f"{sum(r['runtime_s'] for r in R)/len(R):.2f}"]
    L=[]
    for title,rids in (('Text-layer tables (20)',TEXT),('Image tables (5)',IMAGE),('All 25',list(refs))):
        L+=[f'\n#### {title}','| tool | cell acc | loose acc | exact | header | rows | cols | spans | nums changed | missing | misplaced | s/table |','|'+'---|'*12]
        for tn,lab in (('docling','Docling'),('pymupdf_lines','PyMuPDF lines'),('camelot_lattice','Camelot lattice'),('camelot_stream','Camelot stream'),('paddleocr_vl','PaddleOCR-VL'),('mineru25','MinerU 2.5')):
            for v in ('a','b'):
                if title.startswith('All'):
                    R=[x for x in rids if any(r['tool']==tn and r['rid']==x and r['v']==v for r in res)]
                    if v=='b' and tn in('paddleocr_vl','mineru25'): continue
                    if tn in('paddleocr_vl','mineru25'): r=row(tn,'a',rids); name=lab+' (a)'
                    else:
                        if v=='a': continue
                        R=[dict(r) for r in res if r['tool']==tn]; res2=res
                        r=None
                        sel=[x for x in res if x['tool']==tn]
                        H=[x['header_ok'] for x in sel if x['header_ok'] is not None]
                        r=[f"{sum(x['cell_acc'] for x in sel)/len(sel):.3f}",f"{sum(x['loose_acc'] for x in sel)/len(sel):.3f}",f"{sum(x['table_exact'] for x in sel)}/{len(sel)}",f"{sum(H)}/{len(H)}",*[str(sum(x[k] for x in sel)) for k in ('rows_ok','cols_ok','spans_ok','num_changed','num_missing','num_misplaced')],f"{sum(x['runtime_s'] for x in sel)/len(sel):.2f}"]
                        name=lab+' (text layer)'
                else:
                    r=row(tn,v,rids); name=lab+(f' ({v})' if tn in('paddleocr_vl','mineru25') else (' (text layer)' if v=='b' else ' (own)'))
                if r: L.append(f'| {name} | '+' | '.join(r)+' |')
    open(f'{D}/scores.md','w').write('\n'.join(L)); print('\n'.join(L))
    print('\n<th> header marks in model output:',marks)
    for m,ch in changes.items(): print(m,'cells with changed numbers:',len(ch),'on image tables:',sum(c['rid'] in IMAGE for c in ch))
if __name__=='__main__': main()
