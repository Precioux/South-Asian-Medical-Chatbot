import json,csv,unicodedata,re,collections,sys
bad=collections.Counter()
def chk(name,s,ctx):
    if not isinstance(s,str): return
    if unicodedata.normalize('NFC',s)!=s: bad[(name,'not NFC')]+=1; print('nonNFC',name,ctx)
    for ch in s:
        o=ord(ch)
        if 0xE000<=o<=0xF8FF or 0xF0000<=o: bad[(name,'PUA')]+=1; print('PUA',name,ctx,hex(o))
        elif o==0xFFFD: bad[(name,'FFFD')]+=1
        elif (o<32 and ch not in '\n\t') or 0x7f<=o<0xa0 or o in(0x200b,0x200e,0x200f,0x202a,0x202b,0x202c,0x202d,0x202e,0xfeff): bad[(name,'control/format U+%04X'%o)]+=1
def walk(name,o,ctx):
    if isinstance(o,str): chk(name,o,ctx)
    elif isinstance(o,dict):
        for k,v in o.items(): walk(name,v,ctx)
    elif isinstance(o,list):
        for v in o: walk(name,v,ctx)
for f in ['map_filled_v7.jsonl','tables_v8.jsonl','page_text_v10.jsonl','figures_v2.jsonl','figures_v3.jsonl','chunks_v5_256.jsonl']:
    for l in open('out/'+f,encoding='utf-8'):
        r=json.loads(l); walk(f,r,r.get('region_id',r.get('chunk_id')))
for f in ['excluded_v3.csv','excluded_protected.csv','guideline_errata_v3.csv','excluded.csv','id_map.csv']:
    for row in csv.reader(open('out/'+f,encoding='utf-8',newline='')):
        for s in row: chk(f,s,row[:2])
for f in ['chunk_v4_work/item1_figure_children.md']: pass
print(dict(bad))
