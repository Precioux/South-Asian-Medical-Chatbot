"""Lists every table/cell changed by the merged-cell rule, the continued captions and the figure titles -> item1_merged_cells.md, item2_continued.md, item3_figure_titles.md.  Run from phase2/."""
import json,collections
L=lambda p:[json.loads(l) for l in open(p,encoding='utf-8')]
M={r['region_id']:r for r in L('out/map_filled_v8.jsonl')}; C=L('out/chunks_v6_256.jsonl'); A={c['chunk_id']:c for c in L('out/chunks_v5_256.jsonl')}
J=json.load(open('out/chunk_v6_work/merged_cells.json')); W='out/chunk_v6_work'
esc=lambda s:s.replace('|','\\|')
with open(f'{W}/item1_merged_cells.md','w',encoding='utf-8') as f:
    f.write(f"# Merged cells written in every position they cover ({len(J)} tables, {sum(len(x['cells']) for x in J)} cells)\nrow/col are 0-based grid positions; 'table' differs from the heading when the header comes from the first part.\n")
    for x in J:
        f.write(f"\n## table {x['table']} (PDF p{x['page']}): {', '.join(x['chunks'])}\n| source table | row | col | rows x cols | note | text |\n|---|---|---|---|---|---|\n")
        for c in x['cells']: f.write(f"| {c['table']} | {c['row']} | {c['col']} | {c['row_span']}x{c['col_span']} | {esc(c['note'])} | {esc(c['text'])} |\n")
with open(f'{W}/item2_continued.md','w',encoding='utf-8') as f:
    f.write('# Continued tables (header_from)\n| table | page | caption from | chunks | line |\n|---|---|---|---|---|\n')
    for t,r in M.items():
        if r['type']=='table' and r.get('header_from') and not r['excluded']:
            cs=[c for c in C if c.get('table_id')==t]; h=[l for l in cs[0]['text'].split('\n') if '(continued)' in l]
            f.write(f"| {t} | {r['page']} | {cs[0]['parts'].get('caption_from','none')} | {', '.join(c['chunk_id'] for c in cs)} | {esc(h[0]) if h else 'no title printed'} |\n")
T=json.load(open(f'{W}/figure_titles.json'))
with open(f'{W}/item3_figure_titles.md','w',encoding='utf-8') as f:
    f.write(f'# Figure titles taken from the text next to the figure ({len(T)})\n| figure | page | title page | chunk | before (source) | title |\n|---|---|---|---|---|---|\n')
    for k,v in T.items():
        c=next((c for c in C if c.get('figure_id')==int(k)),None)
        f.write(f"| {k} | {v['page']} | {v['title_page']} | {c['chunk_id'] if c else '-'} | {esc(v['old'])} ({v['old_source']}) | {esc(v['new'])} |\n")
over=[c for c in C if c['tokens']>384]
print('chunks',len(C),'same ids',[c['chunk_id'] for c in C]==list(A),'text>384',len(over),'max',max(c['tokens'] for c in over),'embed max',max(c['embed_tokens'] for c in C))
print('merged tables',len(J),'cells',sum(len(x['cells']) for x in J),'table chunks text changed',sum(c['type']=='table' and c['text']!=A[c['chunk_id']]['text'] for c in C),'figure text changed',sum(c['type']=='figure' and c['text']!=A[c['chunk_id']]['text'] for c in C),'text chunks changed',sum(c['type']=='text' and c!=A[c['chunk_id']] for c in C))
