from lib import *
import csv,unicodedata
E=list(csv.DictReader(open('out/guideline_errata_v2.csv',encoding='utf-8')))
n=lambda s:re.sub(r'[\s\^_]','',unicodedata.normalize('NFKC',s or '')).lower().replace('≥','>=').replace('–','-').replace('—','-')
def allstr(r):
    return {'text':r.get('text') or '','cells':' '.join(c['text'] for c in r.get('cells') or []),'text_inside':str(r.get('text_inside') or ''),'ocr_text':r.get('ocr_text') or '','words':' '.join(w[-1] for w in r.get('words') or [] if isinstance(w,list))}
out=[]
pop=open(f'{V1}/poppler_text.txt',encoding='utf-8').read().split('\f')
for i,e in enumerate(E,1):
    p=int(e['page'].split('-')[0]); ids=[int(x) for x in re.findall(r'(?:table|picture|region|figure)\s+(?:picture\s+)?(\d{3,4})\b',e['table_or_text'])]
    exist=[(x,x in ID,ID[x]['page'] if x in ID else None) for x in ids]
    parts=[s.strip() for s in re.split(r';|\.\.\.|CAUTION|STOP|"|,\s(?=STOP)',e['printed']) if len(s.strip())>1] if i!=29 else ['Di','Anticoa','lat','Heart transplantati','Ferric ca','altose','150 ms']
    where={}
    for part in parts:
        hits=[]
        for r in PAGE[p]:
            for k,s in allstr(r).items():
                if n(part) and n(part) in n(s): hits.append((r['region_id'],k))
        pt=n(part) in n(pop[p-1])
        where[part]=(hits[:6],'poppler' if pt else '')
    out.append((i,p,e['table_or_text'],exist,where))
for o in out:
    print(o[0],'p%d'%o[1],'ids',o[3])
    for k,v in o[4].items(): print('      ',repr(k[:50]),v)
json.dump(out,open(f'{T}/t12_errata.json','w'),ensure_ascii=False,indent=1)
