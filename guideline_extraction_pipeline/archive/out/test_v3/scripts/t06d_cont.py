from lib import *
rows=[]
for r in R:
    j=r.get('continues_from')
    if j is None: continue
    s=ID.get(j)
    sec=(r['chapter'],r['section_number'],r['section_title'])==(s['chapter'],s['section_number'],s['section_title'])
    rows.append((r['page'],r['region_id'],r['type'],s['page'],j,s['type'],sec,r.get('n_cols'),s.get('n_cols')))
    def show(x,tail):
        if x['type']=='table':
            cells=sorted(x['cells'],key=lambda c:(c['row'],c['col']))
            sel=[c for c in cells if c['row']>=x['n_rows']-2] if tail else [c for c in cells if c['row']<2]
            return ' | '.join(f"r{c['row']}c{c['col']}:{c['text'][:40]}" for c in sel)
        return x['text'][-130:] if tail else x['text'][:130]
    print(f"## p{s['page']} {j} ({s['type']},{s.get('n_cols')}) -> p{r['page']} {r['region_id']} ({r['type']},{r.get('n_cols')}) samesec={sec}")
    print('   END  :',show(s,True)); print('   START:',show(r,False))
write_csv('t06_continuations.csv',['page','region','type','from_page','from_region','from_type','same_section','n_cols','from_n_cols'],rows)
ct=[(r['region_id'],r['continues_to']) for r in R if r.get('continues_to') is not None]
bad=[(a,b) for a,b in ct if ID[b].get('continues_from')!=a]
rev=[(r['region_id'],r['continues_from']) for r in R if r['type']=='table' and r.get('continues_from') is not None and ID[r['continues_from']].get('continues_to')!=r['region_id']]
print('links',len(rows),'continues_to',len(ct),'not reciprocal',bad,rev)
