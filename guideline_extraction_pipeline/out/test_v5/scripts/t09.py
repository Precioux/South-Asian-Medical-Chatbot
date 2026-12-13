import json,re,collections
R=[json.loads(l) for l in open('out/map_filled_v5.jsonl')]; M={r['region_id']:r for r in R}
n=0
for r in R:
    for x in r.get('refs') or []:
        n+=1
        tg=x.get('targets')
        info=[(t, M[t]['type'], M[t]['page'], (M[t].get('caption_text') or '')[:50]) for t in (tg or [])]
        print(r['region_id'],'p',r['page'],x.get('mention'),x.get('label'),x.get('number'),x.get('status'),info)
print(n)
# independent scan: all "Table N"/"Fig N" mentions in non-caption text
pat=re.compile(r'\b(Table|Figure|Fig\.?|Algorithm|Schema)[\s\-_]*(\d+)',re.I)
tot=collections.Counter(); ex=[]
for r in R:
    if r['type'] in('text','list_item') and r.get('text') and not r.get('excluded'):
        for m in pat.finditer(r['text']):
            tot[m.group(0)[:8]]+=1
            ex.append((r['page'],r['region_id'],m.group(0),'HASREF' if r.get('refs') else '-'))
print(len(ex)); 
for e in ex: print(e)
# caption links
bad=0
for r in R:
    if r.get('caption_of') is not None:
        t=M[r['caption_of']]
        if t['type'] not in('table','picture') or t['page']!=r['page'] and abs(t['page']-r['page'])>1: print('capcheck',r['region_id'],r['caption_of'],t['type'],t['page'],r['page']); bad+=1
print('suspect caption links',bad)
