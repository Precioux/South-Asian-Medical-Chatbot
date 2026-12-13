import os,json,re,collections,unicodedata,sys
os.environ['USE_TF']='0'; os.environ.pop('HF_TOKEN',None)
from transformers import AutoTokenizer
tok=AutoTokenizer.from_pretrained('/mnt/__STORAGE__/scratch/__USERNAME__/hf_cache/hub/models--BAAI--bge-m3/snapshots/5617a9f61b028005a4858fdac845db406aefb181')
nt=lambda s:len(tok(s,add_special_tokens=False)['input_ids'])
R=[json.loads(l) for l in open('out/map_filled_v7.jsonl')]; M={r['region_id']:r for r in R}
C=[json.loads(l) for l in open('out/chunks_v5_256.jsonl')]
out={}
def rep(k,v): out[k]=v; print(k,v)
# C1
inch=collections.defaultdict(list)
for c in C:
    for i in c['region_ids']: inch[i].append(c['chunk_id'])
ne=[r for r in R if not r['excluded']]
missing=[r for r in ne if r['region_id'] not in inch]
exin=[r['region_id'] for r in R if r['excluded'] and r['region_id'] in inch]
unk=[i for i in inch if i not in M]
rep('C1 nonexcl regions',len(ne)); rep('C1 missing',[(r['region_id'],r['page'],r['type'],(r['text'] or '')[:40]) for r in missing][:30]); rep('C1 n missing',len(missing)); rep('C1 excluded in chunks',exin); rep('C1 unknown ids',unk)
# regions[] boxes vs map
bb=0
for c in C:
    for g in c['regions']:
        m=M[g['region_id']]
        if abs(g['box'][0]-m['l'])>0.5 or abs(g['box'][1]-m['t'])>0.5 or abs(g['box'][2]-m['r'])>0.5 or abs(g['box'][3]-m['b'])>0.5 or g['page']!=m['page']: bb+=1
    if set(g['region_id'] for g in c['regions'])!=set(c['region_ids']): out.setdefault('C1 regions!=region_ids',[]).append(c['chunk_id'])
rep('C1 region box mismatch',bb); rep('C1 regions vs region_ids',out.get('C1 regions!=region_ids',[])[:5])
# C2 words in text
def norm(s): return re.sub(r'[\s\^_]','',unicodedata.normalize('NFKC',s or ''))
SECT=collections.defaultdict(list)
for c in C: SECT[c['section']].append(c)
chunk_text={c['chunk_id']:norm(c['text']) for c in C}
chunk_text_s={c['chunk_id']:norm(c['text']+' '+(c.get('search_text') or '')) for c in C}
miss_words=[];nw=0
tot_cells=0; miss_cells=[]
for r in ne:
    cs=inch.get(r['region_id'],[])
    if not cs: continue
    if r['type'] not in('table','picture','page_background') and r.get('words'):
        # words of region joined must occur in some chunk containing it (text only); figure children allowed in search_text
        body=''.join(norm(w[5]) for w in r['words'])
        nw+=len(r['words'])
        ok=any(body in chunk_text[c] for c in cs) or any(body in chunk_text_s[c] for c in cs if r.get('parent_id') is not None)
        if not ok:
            # per-word fallback
            miss=[w[5] for w in r['words'] if not any(norm(w[5]) in chunk_text[c] for c in cs)]
            miss_words.append((r['region_id'],r['page'],r['type'],r.get('parent_id'),len(miss),(' '.join(miss))[:60]))
    if r['type']=='table':
        for chk in cs:
            pass
        img=r.get('show_image_only')
        if img: continue
        tc=[c for c in C if c['table_id']==r['region_id'] or r['region_id'] in c['region_ids']]
        alltext=''.join(chunk_text[c['chunk_id']] for c in tc)
        for cell in r['cells']:
            if not cell['text'].strip(): continue
            tot_cells+=1
            if norm(cell['text']) not in alltext: miss_cells.append((r['region_id'],cell['row'],cell['col'],cell['text'][:40]))
rep('C2 words checked',nw); rep('C2 regions with word-run not in chunk text',len(miss_words)); 
for m in miss_words[:25]: print('  ',m)
rep('C2 cells checked',tot_cells); rep('C2 cells missing',len(miss_cells)); 
for m in miss_cells[:25]: print('  ',m)
json.dump({'miss_words':miss_words,'miss_cells':miss_cells},open('out/test_v7/retest2/c2_detail.json','w'))
# C3
for c in C: c['_tt']=nt(c['text']); c['_et']=nt(c['embed_text'])
over=[(c['chunk_id'],c['type'],c['_tt'],c['_et']) for c in C if c['_tt']>384]
overe=[(c['chunk_id'],c['type'],c['_tt'],c['_et']) for c in C if c['_et']>512]
rep('C3 text>384',over); rep('C3 embed>512',len(overe)); print(sorted(overe,key=lambda x:-x[3])[:15])
print('largest text',sorted([(c['_tt'],c['chunk_id'],c['type']) for c in C],reverse=True)[:8])
mism=[(c['chunk_id'],c['tokens'],c['_tt']) for c in C if c['tokens']!=c['_tt']]; rep('C3 stored tokens != my count',len(mism)); print(mism[:5])
mism2=[(c['chunk_id'],c['embed_tokens'],c['_et']) for c in C if c['embed_tokens']!=c['_et']]; rep('C3 stored embed_tokens != mine',len(mism2)); print(mism2[:5])
json.dump({c['chunk_id']:(c['_tt'],c['_et']) for c in C},open('out/test_v7/retest2/c3_tokens.json','w'))
# C4
bad=[]
for c in C:
    secs={(M[i]['section_number'],M[i]['section_title']) for i in c['region_ids']}
    if len(secs)>1: bad.append((c['chunk_id'],'multi-section',secs))
    elif secs!={(c['section_number'],c['section_title'])}: bad.append((c['chunk_id'],'section mismatch',secs,c['section_number'],c['section_title']))
    ch={M[i]['chapter'] for i in c['region_ids']}
    if ch!={c['chapter']}: bad.append((c['chunk_id'],'chapter',ch,c['chapter']))
    nt_=[i for i in c['region_ids'] if M[i]['type']=='table']; npic=[i for i in c['region_ids'] if M[i]['type']=='picture' and M[i].get('image_png') and M[i].get('parent_id') is None and M[i].get('nested_in') is None]
    if len(nt_)>1: bad.append((c['chunk_id'],'two tables',nt_))
    if len(npic)>1: bad.append((c['chunk_id'],'two figures',npic))
    if nt_ and npic: bad.append((c['chunk_id'],'table+figure',nt_,npic))
rep('C4 bad',bad[:20]); rep('C4 n bad',len(bad))
# C5
b5=[]; ids=collections.Counter(c['chunk_id'] for c in C)
for c in C:
    if ids[c['chunk_id']]>1: b5.append((c['chunk_id'],'dup id'))
    for k in('pdf_pages','printed_pages','region_ids','regions','section','text'):
        if not c.get(k): b5.append((c['chunk_id'],'empty '+k))
    RM={11:'vii',12:'viii',13:'ix'}
    if [RM.get(p,p-13) for p in c['pdf_pages']]!=c['printed_pages']: b5.append((c['chunk_id'],'printed!=pdf-13',c['pdf_pages'],c['printed_pages']))
    pp=sorted({g['page'] for g in c['regions'] if True})
    if not set(c['pdf_pages'])>=set(g['page'] for g in c['regions'] if 'overlap_only' not in g): b5.append((c['chunk_id'],'pages vs regions',c['pdf_pages'],pp))
    for g in c['regions']:
        if not g.get('box') or len(g['box'])!=4: b5.append((c['chunk_id'],'no box',g['region_id']))
rep('C5 bad',b5[:20]); rep('C5 n bad',len(b5))
json.dump(out,open('out/test_v7/retest2/c_results.json','w'),default=str)
