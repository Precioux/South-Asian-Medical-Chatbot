import pymupdf,re,json,collections
d=pymupdf.open('../data/source.pdf')
L=lambda p:[json.loads(l) for l in open(p,encoding='utf-8')]
C=L('out/chunks_v8_256.jsonl');M=L('out/map_filled_v8.jsonl')
pat=r'NEWS|Early Warning|VSDT|Vital Signs Direct|SOFA|Glasgow|GCS|CURB|CRB-?65|PSI\b|Killip|TIMI|HEART score|GRACE|Wells|Geneva|Padua|Caprini|IMPROVE|NYHA|New York Heart|mWHO|WHO class|CHA2DS2|CHADS|HAS-BLED|Child[- ]Pugh|MELD|APACHE|Ranson|BISAP|Blatchford|Rockall|NIHSS|ABCD2|Hunt|WFNS|Fisher|ICH score|Rankin|Wagner|Duke|Framingham|SCORE2|risk score|scoring|\bscore\b|\bscale\b|grading|classification|stratification|criteria|PERC|PESI|Westley|AVPU|RASS|FAST|Severity|Forrester|Stevenson|EHRA|ASA\b|Mallampati|shock index|Baux|Parkland|Rule of'
H=collections.defaultdict(set)
for i in range(d.page_count):
    for m in re.finditer(pat,d[i].get_text(),re.I): H[i+1].add(m.group(0))
for p in sorted(H):
    tabs=[t['region_id'] for t in M if t['page']==p and t['type']=='table' and not t['excluded']]
    pics=[(t['region_id'],t.get('figure_class')) for t in M if t['page']==p and t['type']=='picture' and not t['excluded']]
    if p>16: print(p,sorted(H[p])[:8],'T',tabs,'P',[x[0] for x in pics])
