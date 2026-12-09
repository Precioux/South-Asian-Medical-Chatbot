import sys,json
C=[json.loads(l) for l in open('out/chunks_v8_256.jsonl')]
n=int(sys.argv[-1]) if False else 1500
for p in map(int,sys.argv[1:]):
    print('#################### PDF page',p)
    for c in C:
        if p in c['pdf_pages']:
            print('=====',c['chunk_id'],c['type'],'t',c['table_id'],'f',c['figure_id'],c['pdf_pages'],c['image_path'] or '',c['flags'])
            print(c['text'][:n])
