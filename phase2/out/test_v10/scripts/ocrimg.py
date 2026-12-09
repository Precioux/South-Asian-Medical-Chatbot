# OCR lines that are NOT text-layer text and NOT inside a shown image: is the line (as a string) in the shown text?
exec(open('out/test_v10/scripts/ocrcov.py').read().split('excluded_pages')[0])
import pymupdf
d=pymupdf.open('../data/source.pdf')
excluded_pages=set(range(1,11))|{16,284}
out=[]
for p in range(11,475):
    f=f'out/test_v10/ocr/p{p:04d}.tsv'
    if p in excluded_pages or not os.path.exists(f): continue
    W=d[p-1].get_text('words')
    lines=collections.defaultdict(list)
    for row in csv.DictReader(open(f),delimiter='\t',quoting=csv.QUOTE_NONE):
        if row['level']=='5' and row['text'] and float(row['conf'])>=50:
            x0=int(row['left'])*.36;y0=int(row['top'])*.36;x1=x0+int(row['width'])*.36;y1=y0+int(row['height'])*.36
            cx,cy=(x0+x1)/2,(y0+y1)/2
            if any(w[0]-2<=cx<=w[2]+2 and w[1]-2<=cy<=w[3]+2 for w in W): continue
            if any(a<=cx<=c_ and b<=cy<=dd for a,b,c_,dd in boxes[p]): continue
            lines[(row['block_num'],row['par_num'],row['line_num'])].append((x0,y0,x1,y1,row['text']))
    have=''.join(toks(' '.join(t for q in (p-1,p,p+1) for t in txt[q])))
    tabs=[r for r in M if r['page']==p and r['type']=='table' and not r['excluded']]
    for k,ws in lines.items():
        s=' '.join(w[4] for w in ws); j=''.join(toks(s))
        if len(j)<6 or j in have: continue
        cy=(ws[0][1]+ws[0][3])/2; cx=(ws[0][0]+ws[-1][2])/2
        it=[t['region_id'] for t in tabs if t['l']-2<=cx<=t['r']+2 and t['t']-2<=cy<=t['b']+2]
        out.append((p,round(cy),'in table %s'%it[0] if it else 'OUTSIDE',s))
print(len(out))
for o in out:
    print(*o)
print('--- inside table boxes (count by page)')
print(collections.Counter(o[0] for o in out if o[2]!='OUTSIDE'))
