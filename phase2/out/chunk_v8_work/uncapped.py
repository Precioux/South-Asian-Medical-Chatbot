"""Full (uncapped) search_text of every chunk: runs out/chunk_v6_work/chunk_v6.py with only the cap switched off, into a temporary folder. -> out/chunk_v8_work/uncapped.json"""
import json,os,shutil,subprocess,sys,tempfile
src=open('out/chunk_v6_work/chunk_v6.py').read()
a="    if ntok(txt)<=room: return txt,False\n"; assert src.count(a)==1
with tempfile.TemporaryDirectory() as t:
    for f in ('map_filled_v8.jsonl','guideline_errata_v3.csv','chunks_v5_256.jsonl'): shutil.copy('out/'+f,t)
    s=os.path.join(t,'chunk_uncapped.py'); open(s,'w').write(src.replace(a,"    return txt,False\n"))
    subprocess.run([sys.executable,s,t],check=True,stdout=subprocess.DEVNULL,env=dict(os.environ,PYTHONPATH=os.path.abspath('out/chunk_v6_work')))
    U={c['chunk_id']:c['search_text'] for c in map(json.loads,open(f'{t}/chunks_v6_256.jsonl'))}
V6={c['chunk_id']:c for c in map(json.loads,open('out/chunks_v6_256.jsonl'))}
assert set(U)==set(V6)
for k,c in V6.items():
    if 'search_text_capped' in c['flags']: assert U[k].startswith(c['search_text']) and len(U[k])>len(c['search_text']),k
    else: assert U[k]==c['search_text'],k
json.dump({k:U[k] for k,c in V6.items() if 'search_text_capped' in c['flags']},open('out/chunk_v8_work/uncapped.json','w'),ensure_ascii=False)
print({k:(len(V6[k]['search_text'].split()),len(U[k].split())) for k,c in V6.items() if 'search_text_capped' in c['flags']})
