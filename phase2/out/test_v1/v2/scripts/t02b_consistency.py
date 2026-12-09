import sys; sys.path.insert(0,'out/test_v1/v2/scripts')
from lib import *
sq=lambda s:re.sub(r'\s','',clean(s))
cnt=lambda s:collections.Counter(sq(s))
a=[];b=[];c=[]
for r in R:
    if TEXTLIKE(r) and r.get('in_table') is None:
        w=' '.join(x[5] for x in r['words'])
        if sq(w)!=sq(r['text']):
            a.append((r['page'],r['region_id'],'permuted' if cnt(w)==cnt(r['text']) else 'content',r.get('words_partly_in_table'),r['text'],w))
    if r['type']=='table':
        for x in r['cells']:
            w=' '.join(y[5] for y in x['words'])
            if x['words'] and sq(w)!=sq(x['text']):
                b.append((r['page'],r['region_id'],x['row'],x['col'],r['grid_source'],str(x['verified']),'permuted' if cnt(w)==cnt(x['text']) else 'content',x['text'],w))
            elif not x['words'] and x['text'].strip() and not r['image_table']:
                c.append((r['page'],r['region_id'],x['row'],x['col'],r['grid_source'],str(x['verified']),x['text']))
write_csv('t02_regiontext_vs_words.csv',['page','region_id','kind','words_partly_in_table','text','words'],a)
write_csv('t02_celltext_vs_words.csv',['page','table','row','col','grid_source','verified','kind','cell_text','cell_words'],b)
write_csv('t02_celltext_without_words.csv',['page','table','row','col','grid_source','verified','cell_text'],c)
print('region text!=words',len(a),collections.Counter((x[2],x[3] is not None) for x in a))
for x in a[:60]: print('  ',x[0],x[1],x[2],x[3],'|',x[4][:80],'||',x[5][:80])
print('cell text!=words',len(b),collections.Counter((x[4],x[6]) for x in b))
for x in b: print('  ',x[0],x[1],x[2],x[3],x[4],x[6],'|',x[7][:70],'||',x[8][:70])
print('cell text no words',len(c))
for x in c: print('  ',x)
out=collections.defaultdict(list)
for r in R:
    for w in r.get('words_outside_cells') or []: out[(r['page'],r['region_id'])].append(w[5])
for k,v in out.items(): print('outside',k,' '.join(v))
