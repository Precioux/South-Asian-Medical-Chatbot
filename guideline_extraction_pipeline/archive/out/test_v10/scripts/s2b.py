import json,re,collections,unicodedata
L=lambda p:[json.loads(l) for l in open(p,encoding='utf-8')]
C=L('out/chunks_v8_256.jsonl');M={r['region_id']:r for r in L('out/map_filled_v8.jsonl')};B={c['chunk_id']:c for c in C}
for i in ('s50_cardiovascular_drugs_pregnancy_0008','s50_cardiovascular_drugs_pregnancy_0017','s25_severe_acute_respiratory_0017','s25_severe_acute_respiratory_0023','s34_acute_pulmonary_edema_0016','s15_acute_metabolic_complication_0018'):
    c=B[i];print(i,c['flags'],'\n   TEXT',repr(c['text'][:200]),'\n   SEARCH head',repr(c['search_text'][:120]),'\n   tail',repr(c['search_text'][-160:]))
j=B['s50_cardiovascular_drugs_pregnancy_0008']['search_text']+' '+B['s50_cardiovascular_drugs_pregnancy_0017']['search_text']
sq=lambda s:re.sub(r'[\s;]+','',s)
print('9275 joined only: missing',[x['text'] for x in M[9275]['cells'] if x['text'].strip() and sq(x['text']) not in sq(j)])
for v in ('chunks_v2_256','chunks_v3_256'):
    for c in L(f'out/{v}.jsonl'):
        if c['chunk_id']=='s34_acute_pulmonary_edema_0016': print(v,c['type'],c['pdf_pages'],c['text'][:100])
from transformers import AutoTokenizer
import os
t=AutoTokenizer.from_pretrained(os.environ['BGE_M3_DIR'])
w=[len(t(c['embed_text'])['input_ids']) for c in C];print('with special tokens >512:',[(c['chunk_id'],n) for c,n in zip(C,w) if n>512])
# table cells / text in embed_text
sq2=lambda s:re.sub(r'[\s\^_\*;|]+','',unicodedata.normalize('NFKC',s))
byt=collections.defaultdict(str)
for c in C:
    if c['type']=='table': byt[c['table_id']]+=sq2(c['embed_text'])
print('table cells absent from embed_text',[(t_,x['row'],x['col'],x['text'][:40]) for t_,s in byt.items() for x in M[t_]['cells'] if x['text'].strip() and sq2(x['text']) not in s][:20])
miss=[]
for c in C:
    if c['type']=='text':
        a=collections.Counter(sq2(w) for w in c['text'].split()); e=sq2(c['embed_text'])
        d=[w for w in a if w and w not in e]
        if d: miss.append((c['chunk_id'],d[:5]))
print('text words absent from embed_text',len(miss),miss[:8])
n=[ (c['chunk_id'],c['type']) for c in C if len(c['text'].split())>0 and not c['embed_text']];print(n)
print('text>384',sum(c['tokens']>384 for c in C),max(c['tokens'] for c in C),collections.Counter(c['type'] for c in C if c['tokens']>384))
print('p433 regions',[ {k:M[i].get(k) for k in ('type','page','l','t','r','b','figure_class','text_inside','ocr_text')} for i in (8583,8585)])
