import sys; sys.path.insert(0,'out/test_v3/scripts')
from lib import *
bad=[];ns=0
def walk(o,path):
    if isinstance(o,str): yield path,o
    elif isinstance(o,dict):
        for k,v in o.items(): yield from walk(v,path+'.'+k)
    elif isinstance(o,list):
        for i,v in enumerate(o): yield from walk(v,path+'[]')
cnt=collections.Counter()
for r in R:
    for path,s in walk(r,''):
        ns+=1
        pr=[]
        if any(0xE000<=ord(c)<=0xF8FF for c in s): pr.append('private-use')
        if '�' in s: pr.append('U+FFFD')
        ctl={hex(ord(c)) for c in s if unicodedata.category(c)=='Cc' and not (c=='\n' and path in('.text_inside',))}
        if ctl: pr.append('control '+','.join(sorted(ctl)))
        if unicodedata.normalize('NFC',s)!=s: pr.append('not NFC')
        other={hex(ord(c)) for c in s if unicodedata.category(c) in('Cf','Cn','Cs','Co') and not 0xE000<=ord(c)<=0xF8FF}
        if other: pr.append('format/unassigned '+','.join(sorted(other)))
        for x in pr: bad.append((r['page'],r['region_id'],path,x,s[:100])); cnt[x]+=1
print('strings',ns,'bad',len(bad),cnt)
write_csv('t04_bad_chars.csv',['page','region_id','field','problem','string'],bad)
for b in bad[:40]: print(b)
for fn in ('out/excluded.csv','out/excluded_protected.csv','out/guideline_errata_v2.csv'):
    s=open(fn,encoding='utf-8').read(); print(fn,'PUA',sum(0xE000<=ord(c)<=0xF8FF for c in s),'FFFD',s.count('�'),'ctl',sum(unicodedata.category(c)=='Cc' and c not in '\r\n' for c in s),'NFC',unicodedata.is_normalized('NFC',s))
# ---- superscripts (pdfium: smaller than the preceding/following char on the line and raised baseline)
def info(p):
    tp=DOC[p-1].get_textpage(); H=DOC[p-1].get_size()[1]; out=[]
    for c in chars(p):
        i=c[5]
        if c[0].isspace(): out.append(None); continue
        x=ctypes.c_double(); y=ctypes.c_double(); C.FPDFText_GetCharOrigin(tp.raw,i,ctypes.byref(x),ctypes.byref(y))
        m=C.FS_MATRIX(); C.FPDFText_GetMatrix(tp.raw,i,ctypes.byref(m))
        size=C.FPDFText_GetFontSize(tp.raw,i)*abs(m.d or 1)
        out.append((c,size,x.value,H-y.value))
    return out
spans=[]
for p in range(1,475):
    I=[x for x in info(p) if x]
    # chars that are small and raised relative to a bigger char close to the left or right
    flag=[]
    for k,(c,s,x,y) in enumerate(I):
        up=False
        for j in list(range(k-1,max(k-8,-1),-1))+list(range(k+1,min(k+8,len(I)))):
            c2,s2,x2,y2=I[j]
            if s2>s/0.85 and abs((c2[1]+c2[3])/2-(c[1]+c[3])/2)<40 and 1.2<y2-y<0.75*s2:
                gap=min(abs(c[1]-c2[3]),abs(c2[1]-c[3]))
                if gap<6 or abs(j-k)>1: up=gap<20; 
                if up: break
        flag.append(up)
    k=0
    while k<len(I):
        if flag[k]:
            j=k
            while j+1<len(I) and flag[j+1] and abs(I[j+1][3]-I[k][3])<1 and I[j+1][0][1]-I[j][0][3]<3: j+=1
            g=I[k:j+1]
            spans.append((p,''.join(x[0][0] for x in g),(g[0][0][1],min(x[0][2] for x in g),g[-1][0][3],max(x[0][4] for x in g))))
            k=j+1
        else: k+=1
# map ^ marks
MW=collections.defaultdict(list)
for r in R:
    for w in (r.get('words') or [])+(r.get('words_outside_cells') or [])+[w for c in r.get('cells') or [] for w in c['words']]:
        MW[w[0]].append((w,r['region_id']))
res=[]
used=set()
for p,t,b in spans:
    cx,cy=(b[0]+b[2])/2,(b[1]+b[3])/2
    h=[(w,i) for w,i in MW[p] if w[1]-0.6<=cx<=w[3]+0.6 and w[2]-2<=cy<=w[4]+2]
    ok=any('^' in w[5] and clean(decode(p,t))[:1] in w[5] for w,i in h)
    if ok: used.update((p,tuple(w[1:5])) for w,i in h if '^' in w[5])
    res.append((p,t,[round(v,1) for v in b],ok,' '.join(w[5] for w,i in h)[:60],h[0][1] if h else None))
marks=[(w[0],w[5],i,(w[0],tuple(w[1:5])) in used) for p in MW for w,i in MW[p] if '^' in w[5]]
nm=sum(w[1].count('^') for w in marks)
print('pdfium superscript spans',len(spans),'with ^ in map',sum(x[3] for x in res),'without',sum(not x[3] for x in res))
print('map words containing ^',len(marks),'^ chars',nm,'map ^ words with no pdfium superscript span',sum(not m[3] for m in marks))
write_csv('t04_superscripts.csv',['page','pdf_span','box','written_with_caret','map_words','region_id'],res)
write_csv('t04_caret_words_without_span.csv',['page','word','region_id'],[m[:3] for m in marks if not m[3]])
for x in res:
    if not x[3]: print('  NO^',x[0],repr(x[1]),x[4],x[2])
for m in marks:
    if not m[3]: print('  ^ nospan',m[:3])
for p in (72,74,75,280): print(p,'10^9 words',[w[5] for w,i in MW[p] if '10^9' in w[5]],'plain 109',[w[5] for w,i in MW[p] if re.search(r'(?<!\d)109/L',w[5])])
# any 109/L or ×109 anywhere incl text and cell text
print('unmarked power of ten anywhere:',[(r['page'],r['region_id']) for r in R for path,s in walk(r,'') if re.search(r'[×x]\s*10[3-9](?![\d])|(?<!\d)10[369]/[Ll]',s)])
