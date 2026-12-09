import json,unicodedata,collections,csv,re,sys
def strs(o,path=''):
    if isinstance(o,str): yield path,o
    elif isinstance(o,dict):
        for k,v in o.items(): yield from strs(v,path+'/'+k)
    elif isinstance(o,list):
        for i,v in enumerate(o): yield from strs(v,path)
files=['map_filled_v7.jsonl','tables_v8.jsonl','page_text_v10.jsonl','figures_v2.jsonl','figures_v3.jsonl','chunks_v5_256.jsonl']
bad=collections.Counter(); ex=collections.defaultdict(list); n=0
for f in files:
    for l in open('out/'+f,encoding='utf-8'):
        r=json.loads(l)
        for p,s in strs(r):
            n+=1
            key=p.split('/')[1] if '/' in p else p
            if unicodedata.normalize('NFC',s)!=s: bad[(f,'nfc',key)]+=1; ex[(f,'nfc',key)].append(r.get('region_id',r.get('chunk_id')))
            for ch in s:
                o=ord(ch); cat=unicodedata.category(ch)
                if 0xE000<=o<=0xF8FF or o>=0xF0000: k='PUA'
                elif ch=='�': k='FFFD'
                elif cat=='Cc' and ch not in '\n\t': k='ctrl%02x'%o
                elif ch in '\n\t': k='newline/tab'
                elif cat=='Cf' and o not in(0x200c,0x200d): k='fmt%04x'%o
                elif 0xD800<=o<=0xDFFF: k='surrogate'
                else: continue
                bad[(f,k,key)]+=1; ex[(f,k,key)].append(r.get('region_id',r.get('chunk_id')))
for f in ['guideline_errata_v3.csv','excluded.csv','excluded_protected.csv']:
    for row in csv.reader(open('out/'+f,encoding='utf-8')):
        for s in row:
            if unicodedata.normalize('NFC',s)!=s: bad[(f,'nfc','row')]+=1; ex[(f,'nfc','row')].append(row[:2])
            for ch in s:
                if 0xE000<=ord(ch)<=0xF8FF or ch=='�' or (unicodedata.category(ch)=='Cc' and ch not in'\n\t'): bad[(f,'badchar','row')]+=1
print('strings',n)
for k,v in sorted(bad.items()): print(k,v,sorted(set(map(str,ex[k])))[:8])
