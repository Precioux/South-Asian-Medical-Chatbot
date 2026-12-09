import json,csv,os,hashlib,re,collections,sys
os.environ['USE_TF']='0';os.environ.pop('HF_TOKEN',None)
from transformers import AutoTokenizer
tok=AutoTokenizer.from_pretrained(os.environ['BGE_M3_DIR'])
L=lambda p:[json.loads(l) for l in open(p)]
a=L('test_v11/chunks_v9_as_tested.jsonl');b=L('chunks_v10_256.jsonl')
A={x['chunk_id']:x for x in a};B={x['chunk_id']:x for x in b}
ch=[r['chunk_id'] for r in csv.DictReader(open('test_v12/changed.tsv'),delimiter='\t')]
mp={r['region_id']:r for r in L('map_filled_v8.jsonl')}
print('types',collections.Counter(x['type'] for x in b))
mx=max(len(tok(x['embed_text'])['input_ids']) for x in b);print('max embed with special',mx)
bad=[(x['chunk_id'],x['tokens'],len(tok(x['text'],add_special_tokens=False)['input_ids'])) for x in b if x['tokens']!=len(tok(x['text'],add_special_tokens=False)['input_ids'])];print('tokens mismatch',len(bad),bad[:5])
bad=[(x['chunk_id'],x['embed_tokens'],len(tok(x['embed_text'],add_special_tokens=False)['input_ids'])) for x in b if x['embed_tokens']!=len(tok(x['embed_text'],add_special_tokens=False)['input_ids'])];print('embtok mismatch',len(bad),bad[:5])
over=[(x['tokens'],x['chunk_id'],x['type']) for x in b if x['type']=='table' and x['tokens']>384];print('table over384',len(over),max(over))
print('non-table over 384',[(x['chunk_id'],x['tokens']) for x in b if x['type']!='table' and x['tokens']>384])
def fl(p):return [x['chunk_id'] for x in b if any(f==p or f.startswith(p) for f in x['flags'])]
for p in ['title_added','interpretation_added','band_table_repeated','fda_definitions_added','condition_lists_added','notes_cut_in_embed_text','cylinder','title_or_note','search_split','generic_caption','print_misaligned','search_text_capped']:
    l=fl(p);print(p,len(l),l if len(l)<=14 else '')
print('split groups',len({x['split_of'] for x in b if x.get('split_of')}), collections.Counter((x['split_of'],x['type']) for x in b if x.get('split_of')))
for g in {x['split_of'] for x in b if x.get('split_of')}:
    m=[x for x in b if x.get('split_of')==g]
    print(g,[x['chunk_id'][-4:] for x in m],'same text',len({x['text'] for x in m})==1,'same img',len({x['image_path'] for x in m})==1)
print('show_image_only',[(x['chunk_id'],x['table_id'],x['image_path']) for x in b if x['show_image_only']])
print('figures no image',[x['chunk_id'] for x in b if x['type']=='figure' and not x['image_path']])
imgs={x['image_path'] for x in b if x['image_path']};print('image chunks',sum(1 for x in b if x['image_path']),'distinct',len(imgs),'missing',[i for i in imgs if not os.path.exists('handoff_part2/'+i)])
man=list(csv.DictReader(open('handoff_part2/MANIFEST.csv')));print('manifest rows',len(man),man[0].keys())
allf=[os.path.relpath(os.path.join(d,f),'handoff_part2') for d,_,fs in os.walk('handoff_part2') for f in fs];print('files',len(allf))
k=list(man[0].keys());bad=[]
for r in man:
    p='handoff_part2/'+r[k[0]]; d=open(p,'rb').read()
    if str(len(d)) not in r.values() or hashlib.sha256(d).hexdigest() not in r.values(): bad.append(r[k[0]])
print('manifest bad',bad,'not listed',set(allf)-{r[k[0]] for r in man})
print('chunks copy same',open('handoff_part2/chunks_v10_256.jsonl','rb').read()==open('chunks_v10_256.jsonl','rb').read())
print('errata copy same',open('handoff_part2/guideline_errata.csv','rb').read()==open('guideline_errata_v5.csv','rb').read())
E=list(csv.DictReader(open('guideline_errata_v5.csv')));print('errata rows',len(E),E[38],E[36]['page'],E[37]['page'])
print('--- errata ids on changed chunks')
for c in ch:
    if B[c]['errata_ids']: print(c,B[c]['errata_ids'],A[c]['errata_ids'])
print('E39 chunks',[x['chunk_id'] for x in b if 'E39' in x['errata_ids']])
print('--- rows for pages of changed chunks')
pg={p for c in ch for p in B[c]['pdf_pages']}
for i,r in enumerate(E):
    if r['page'].isdigit() and int(r['page']) in pg: print('E%02d'%(i+1),r['page'],r['table_or_text'],'|',r['printed'],'| chunks with',[x['chunk_id'][-18:] for x in b if 'E%02d'%(i+1) in x['errata_ids']])
print('--- id map')
im=list(csv.DictReader(open('id_map_v10.csv')))
print(len(im),[r['old_chunk_id'] for r in im]==[x['chunk_id'] for x in b],all(r['old_chunk_id']==r['new_chunk_id'] for r in im))
m9=L('chunks_v9_256.jsonl');M={x['chunk_id']:x for x in m9}
changed16={x['chunk_id'] for x in b if x!=M[x['chunk_id']]}
mod={r['new_chunk_id']:r['change'] for r in im if r['change']!='unchanged'}
print('idmap modified',len(mod),'vs v9 diff',len(changed16),'missing',changed16-set(mod),'extra',set(mod)-changed16)
print('idmap vs tested diff',len([c for c in A if A[c]!=B[c]]))
for k_,v in mod.items(): print(k_[-30:],v)
print('--- content lost / pages / regions')
for c in ch:
    o,n=A[c],B[c]
    for key in ('text','embed_text','search_text'):
        ol=[l for l in (o.get(key) or '').split('\n') if l.strip()];nt=n.get(key) or ''
        lost=[l for l in ol if l not in nt]
        if lost: print('LOST',c,key,lost)
    lostr=set(o['region_ids'])-set(n['region_ids'])
    if lostr: print('lost regions',c,lostr)
    rp={r['page'] for r in n['regions']}
    own={r['page'] for r in n['regions'] if r.get('role') not in('title','note','caption','repeated_table') and not r.get('overlap_only')}
    if set(n['pdf_pages'])!=own or n['printed_pages']!=[str(p-13) if isinstance(n['printed_pages'][0],str) else p-13 for p in n['pdf_pages']]:
        print('PAGES',c,n['pdf_pages'],n['printed_pages'],'own',own,'all',rp,[(r['page'],r.get('role')) for r in n['regions'] if r['page'] not in own][:3])
    if set(r['region_id'] for r in n['regions'])!=set(n['region_ids']): print('regions!=ids',c)
    for r in n['regions']:
        m=mp[r['region_id']]
        if m['page']!=r['page'] or any(abs(m[k2]-v)>0.01 for k2,v in zip('ltrb',r['box'])): print('box differs',c,r,[m[k2] for k2 in 'ltrb'])
        if r.get('role') in('title','note'):
            t=(m.get('text') or '')
            inside=t and re.sub(r'\W','',t) in re.sub(r'\W','',n['text'])
            if t and not inside: print('role-region only partly shown',c[-18:],r['region_id'],r['role'],'partial=',r.get('partial'),repr(t[:80]),len(t))
print('--- flags of changed')
for c in ch: print(c[-34:],B[c]['pdf_pages'],B[c]['flags'])
