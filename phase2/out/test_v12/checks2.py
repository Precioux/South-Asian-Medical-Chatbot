import json,re,collections,csv
L=lambda p:[json.loads(l) for l in open(p)]
b=L('chunks_v10_256.jsonl');B={x['chunk_id']:x for x in b}
v8=L('chunks_v8_256.jsonl');print('ids=v8',[x['chunk_id'] for x in v8]==[x['chunk_id'] for x in b])
v9=L('chunks_v9_256.jsonl');h9=L('handoff_part2_v9/chunks_v9_256.jsonl');print('handoff v9 == chunks_v9',h9==v9)
mp={r['region_id']:r for r in L('map_filled_v8.jsonl')}
T=[x for x in b if x['type']=='table']
print('tables ids',len({x['table_id'] for x in T}))
print('table chunk starting with |',[x['chunk_id'] for x in T if x['text'].lstrip().startswith('|')])
print('--- table pdf_pages differing from table region page')
for x in T:
    tp=mp[x['table_id']]['page'] if x['table_id'] in mp else None
    if x['pdf_pages']!=[tp]: print(x['chunk_id'],x['table_id'],x['pdf_pages'],'table page',tp,x['flags'])
for s in ['IX. COMPLICATIONS','III. ETIOLOGY AND RISK FACTORS']:
    print(s,[x['chunk_id'] for x in T if s in x['text'].split('\n|')[0]])
print('verified',collections.Counter(str(x['verified']) for x in b))
print('words nontext',[x['chunk_id'] for x in b if x['type']!='text' and x.get('words')])
print('image on non figure/imageonly',[x['chunk_id'] for x in b if x['image_path'] and x['type']!='figure' and not x['show_image_only']])
print('roles',collections.Counter(r.get('role') for x in b for r in x['regions']))
print('partial role regions',[(x['chunk_id'],r['region_id'],r.get('role')) for x in T for r in x['regions'] if r.get('partial')][:10])
def show(c): x=B[c]; print('=====',c,x['type'],x['pdf_pages'],x['flags'],x.get('split_of'),x.get('table_id'),x.get('parts'));print(x['text'][:900])
for c in ['s50_cardiovascular_drugs_pregnancy_0002','s03_early_warning_score_0006','s46_infectious_endocarditis_0043','s04_shock_0025','s45_infectious_endocarditis_0007','s45_infectious_endocarditis_0008','s46_infectious_endocarditis_0007','s46_infectious_endocarditis_0008','s33_pulmonary_embolism_0017','s14_cardiopulmonary_arrest_basic_0009']: show(c)
print('--- embed of s03_0003 / s49_0013');print(B['s03_early_warning_score_0003']['embed_text']);print('---------');print(B['s49_management_cardiovascular_diseases_0013']['embed_text'][-600:])
print('FDA in embed',[x['chunk_id'] for x in b if 'fda_definitions_added' in x['flags'] and 'FDA Drug Classifications' in x['embed_text']])
def where(s,types=None): return [x['chunk_id'] for x in b if s in x['text'] and (not types or x['type'] in types)]
for s in ['Controlled study in women fall','Rating X','Native sever coarctation','Pulmonary arterial hypertension of any cause','Aortic dilatation 45-50mm','450 mL blood and 63 mL','Score NEWS-2 ≥ 5 indicate','Long-action Nitrate','Intermediate | 2 - 6','2 - 6','Ward-based response','paediatric','mWHO II-III']:
    print(repr(s),where(s)[:14])
for c in ['s14_cardiopulmonary_arrest_basic_0033','s14_cardiopulmonary_arrest_basic_0054','s14_cardiopulmonary_arrest_basic_0034','s14_cardiopulmonary_arrest_basic_0055','s14_cardiopulmonary_arrest_basic_0056']:
    show(c); st=B[c]['search_text']; print('SEARCH:',st[:300],'| has',[k for k in ['bicarbonate','lteplase','CO,','B-Blocker','Blocker'] if k in st])
print('title_or_note pages',sorted({(p,x['chunk_id'][-20:]) for x in b if 'title_or_note_transcribed_from_image' in x['flags'] for p in x['pdf_pages']}))
for x in b:
    if x['table_id'] in (8423,) or x['table_id']==3157: print(x['chunk_id'],x['table_id'],x['parts'],x['text'][:150].replace('\n',' / '),'...',x['text'][-200:].replace('\n',' / '))
print('p411/421 merged',[(x['chunk_id'],x['pdf_pages']) for x in b if 'continued from the previous page' in x['text']])
print('fig 1671',[(x['chunk_id'],x['text'][:80]) for x in b if x['figure_id']==1671])
print('Ons et',where('Ons et of actio'))
