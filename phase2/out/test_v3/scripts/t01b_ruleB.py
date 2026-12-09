import json,collections
L=lambda f:{r['region_id']:r for r in map(json.loads,open('out/'+f,encoding='utf-8'))}
pairs=[('map_filled_v3.jsonl','map_filled_v4.jsonl'),('tables_v4.jsonl','tables_v5.jsonl'),('page_text_v8.jsonl','page_text_v9.jsonl')]
ADDR=['page','l','t','r','b','region_id','docling_ref','parent_id','caption_of','continues_from']
for a,b in pairs:
    A,B=L(a),L(b); print('==',a,len(A),'->',b,len(B))
    print(' lost ids',sorted(set(A)-set(B))[:10],'new ids',sorted(set(B)-set(A))[:30])
    for k in ADDR+['continues_to']:
        ca=sum(1 for r in A.values() if r.get(k) is not None); cb=sum(1 for r in B.values() if r.get(k) is not None)
        print(' ',k,ca,'->',cb, '' if ca==cb else '<<DIFF')
    ch=collections.Counter(); lostk=collections.Counter(); ex={}
    for i,r in A.items():
        if i not in B: continue
        for k,v in r.items():
            if k not in B[i]: lostk[k]+=1
            elif B[i][k]!=v: ch[k]+=1; ex.setdefault(k,(i,r['page']))
    print(' fields lost',dict(lostk)); print(' fields changed',dict(ch)); print(' example',ex)
    # link validity in B
    ids=set(B); bad=[(i,k,r[k]) for i,r in B.items() for k in('parent_id','caption_of','continues_from','continues_to','split_from','duplicate_of') if r.get(k) is not None and r[k] not in ids]
    print(' bad links',len(bad),bad[:10])
    # new regions' addressing
    for i in sorted(set(B)-set(A)):
        r=B[i]; print('  new',i,r['page'],r['type'],{k:r.get(k) for k in ('parent_id','caption_of','continues_from','docling_ref','source')})
# consistency tables_v5 vs map v4 and text v9 vs map v4
M=L('map_filled_v4.jsonl'); T=L('tables_v5.jsonl'); S=L('page_text_v9.jsonl')
print('tables not in map',len(set(T)-set(M)),'map tables not in tables_v5',len([i for i,r in M.items() if r['type']=='table' and i not in T]))
d=collections.Counter()
for i,t in T.items():
    for k,v in t.items():
        if i in M and M[i].get(k)!=v: d[k]+=1
print('tables_v5 vs map differing fields',dict(d))
d=collections.Counter()
for i,t in S.items():
    for k,v in t.items():
        if i in M and M[i].get(k)!=v: d[k]+=1
print('text_v9 vs map differing fields',dict(d), 'text regions not in map',len(set(S)-set(M)))
