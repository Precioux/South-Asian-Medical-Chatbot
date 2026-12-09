import sys,json
C=list(map(json.loads,open('out/chunks_v7_256.jsonl')))
for a in sys.argv[1:]:
    for c in C:
        if c['chunk_id']==a or (a.startswith('p') and int(a[1:]) in c['pdf_pages'] and c['type']!='text') or (a.startswith('t') and a[1:].isdigit() and c['table_id']==int(a[1:])):
            print('=====',c['chunk_id'],c['type'],c['pdf_pages'],c['table_id'],c['figure_id'],c['image_path'],c['verified'],c['parts'] if c['type']=='table' else '')
            print(c['text'])
