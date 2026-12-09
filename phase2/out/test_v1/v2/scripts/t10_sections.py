from lib import *
S=json.load(open('../out/pipeline/stage4_chunk/sections.json'))
# independent parse of the printed table of contents, pages 9-10 (Poppler -layout)
import subprocess
toc=subprocess.run([f'{V1}/poppler_env/bin/pdftotext','-f','9','-l','10','-layout','../data/source.pdf','-'],capture_output=True,text=True).stdout
open(f'{T}/t10_toc.txt','w').write(toc)
nm=lambda s:re.sub(r'[^a-z0-9]','',s.lower())
entries=[];buf=''
chap=None
for line in toc.split('\n'):
    s=line.strip()
    if not s: continue
    if re.match(r'(?i)chapter\s',s): chap=s; buf=''; continue
    m=re.match(r'^(\d{1,2})\s*[\.\)]\s*(.*)$',s)
    if m: buf=s
    elif buf: buf+=' '+s
    else: continue
    e=re.match(r'^(\d{1,2})\s*[\.\)]\s*(.*?)[\s\.…]{2,}(\d{1,3})$',buf)
    if e: entries.append((chap,int(e.group(1)),e.group(2).strip(' .…'),int(e.group(3)))); buf=''
print('TOC entries parsed',len(entries),'sections.json',len(S['sections']))
sj=S['sections']
mism=[]
for a,b in zip(entries,sj):
    if a[3]!=b['printed_page'] or a[1]!=b['number'] or nm(a[2])[:15]!=nm(b['title_toc'])[:15]: mism.append((a,b['number'],b['title_toc'],b['printed_page']))
print('toc vs sections.json mismatches',mism)
bysec=collections.defaultdict(list)
ordered=sorted(R,key=lambda r:(r['page'],r['order']))
for r in ordered:
    if r['section_number'] is not None: bysec[(r['chapter'],r['section_number'])].append(r)
print('sections in map',len(bysec))
fails=[];starts=[]
for b in sj:
    k=(b['chapter'],b['number']); L=bysec.get(k,[])
    if not L: fails.append((k,'absent')); continue
    first=L[0]; pg=b['printed_page']+13
    starts.append((b['number'],b['chapter'],pg,first['page'],first['order'],first['region_id'],first['type'],(first.get('text') or '')[:70],b['title']))
    if first['page']!=pg: fails.append((k,'first region on page',first['page'],'expected',pg))
    if nm(b['heading_line'])[:12] not in nm(first.get('text') or '') and nm(first.get('text') or '')[:12] not in nm(b['heading_line']): fails.append((k,pg,'first region is not the heading',first['region_id'],(first.get('text') or first['type'])[:60]))
    if first['order']!=0: 
        before=[(r['order'],(r.get('text') or r['type'])[:40],r['section_number']) for r in PAGE[first['page']] if r['order']<first['order']]
        fails.append((k,pg,'heading not first on its page; regions before it belong to previous section',before[:6]))
    if any(r['section_title']!=b['title'] for r in L): fails.append((k,'title differs',{r['section_title'] for r in L},b['title']))
    pp=[r['page'] for r in L]
    if sorted(pp)!=pp or any(q-p>1 for p,q in zip(sorted(set(pp)),sorted(set(pp))[1:])): fails.append((k,'pages not contiguous'))
for x in starts: print(x)
print('start failures',len(fails)); [print('  ',f) for f in fails]
nos=[(r['page'],r['region_id'],r['type'],r['chapter'],(r.get('text') or '')[:60]) for r in R if not r['excluded'] and r['section_number'] is None]
c=collections.Counter()
for r in R:
    if not r['excluded'] and r['section_number'] is None: c[(r['page'],r['section_title'],r['chapter'])]+=1
print('non-excluded without section number',len(nos),sorted(c.items(),key=lambda x:x[0][0]))
print('non-excluded without section_title',sum(1 for r in R if not r['excluded'] and r['section_title'] is None))
# footers
pf=[];nofoot=[];checked=0
PT=open(f'{V1}/poppler_text.txt',encoding='utf-8').read().split('\f')
for p in range(14,475):
    lines=[l.strip() for l in PT[p-1].split('\n') if l.strip()]
    W,H=DOC[p-1].get_size()
    bottom=[w[4] for w in poppler()[p] if w[1]>H-75 and re.fullmatch(r'\d{1,3}',w[4])]
    if not bottom: nofoot.append(p); continue
    checked+=1
    if str(p-13) not in bottom: pf.append((p,bottom,p-13))
print('footers checked',checked,'wrong',pf,'pages without a footer number',len(nofoot),nofoot)
bad=[(r['page'],r['region_id'],r['printed_page']) for r in R if r['printed_page']!=(r['page']-13 if r['page']>=14 else None)]
print('printed_page field wrong',len(bad),bad[:5])
fm=[(r['page'],r['region_id'],r['text']) for r in R if r['type']=='page_footer' and r['page']>=14 and (r['text'] or '').strip()!=str(r['page']-13)]
print('page_footer region text != page-13',len(fm),fm[:20])
json.dump(starts,open(f'{T}/t10_starts.json','w'))
