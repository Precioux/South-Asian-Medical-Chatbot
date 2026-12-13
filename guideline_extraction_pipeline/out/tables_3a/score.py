"""Score every tool output against reference_tables.json -> scores.json, scores.md"""
from common import *
from collections import Counter,defaultdict
import statistics as st
KIND_OVERRIDE={2303:'merged',2305:'merged',2309:'simple',5717:'simple',6815:'inpicture',6871:'continued',8117:'simple',8423:'image',3297:'image'}
NUMRE=re.compile(r'\d+(?:[.,]\d+)?(?:\^\d+)?')
def nums(s): return NUMRE.findall(s)
def toks(s): return norm(s).split(' ') if norm(s) else []
def score(ref,tool,variant):
    key='text_words' if variant=='b' else 'text_own'
    tc={}
    for c in tool['cells']: tc.setdefault((c['r'],c['c']),c)
    rc={(c['r'],c['c']):c for c in ref['cells']}
    ok=[k for k,c in rc.items() if k in tc and norm(tc[k].get(key,''))==norm(c['text'])]
    # blank ref cells matched by a missing tool cell are NOT credited (tool must output the cell)
    nr=max([c['r']+c['rs'] for c in tool['cells']],default=0); ncl=max([c['c']+c['cs'] for c in tool['cells']],default=0)
    rspans={(c['r'],c['c'],c['rs'],c['cs']) for c in ref['cells'] if c['rs']>1 or c['cs']>1}
    tspans={(c['r'],c['c'],c['rs'],c['cs']) for c in tool['cells'] if c['rs']>1 or c['cs']>1}
    hdr=[k for k,c in rc.items() if c['r']<ref['header_rows']]
    r_all=Counter(n for c in ref['cells'] for n in nums(c['text'])); t_all=Counter(n for c in tool['cells'] for n in nums(norm(c.get(key,''))))
    missing=sum((r_all-t_all).values()); changed=sum((t_all-r_all).values())
    misplaced=0
    for k,c in rc.items():
        if k in tc:
            rn=Counter(nums(c['text'])); tn=Counter(nums(norm(tc[k].get(key,''))))
            # number present in the tool table but in another cell than the reference's
            misplaced+=sum(min((tn-rn)[n],(r_all-Counter())[n]-0) for n in (tn-rn) if n in t_all and (r_all[n]>0))
    words=Counter(t for w in table_words(ref['rid']) for t in toks(w['text']))
    tw=Counter(t for c in tool['cells'] for t in toks(c.get(key,'')))
    wm=sum((words-tw).values()); wd=sum((tw-words).values()) if words else None
    return dict(cell_acc=len(ok)/len(rc),n_ref=len(rc),n_tool=len(tool['cells']),table_exact=int(len(ok)==len(rc)==len(tool['cells']) and rspans==tspans),
                rows_ok=int(nr==ref['nrows']),cols_ok=int(ncl==ref['ncols']),spans_ok=int(rspans==tspans),
                header_ok=(None if not hdr else int(all(k in ok for k in hdr))),num_missing=missing,num_changed=changed,num_misplaced=misplaced,
                words_missing=wm,words_dup=wd,runtime_s=tool['runtime_s'])
def main():
    refs={r['rid']:r for r in json.load(open('out/tables_3a/reference_tables.json'))['tables']}
    S=json.load(open('out/tables_3a/reference_set.json'))['tables']; kind={t['region_id']:KIND_OVERRIDE.get(t['region_id'],t['kind_selected']) for t in S}
    res=[]
    for tn in sorted(os.listdir('out/tables_3a/tool_out')):
        for rid,ref in refs.items():
            tool=json.load(open(f'out/tables_3a/tool_out/{tn}/{rid}.json'))
            for v in ('a','b'):
                if v=='b' and ref['image_table']: continue
                res.append(dict(tool=tn,rid=rid,kind=kind[rid],variant=v,**score(ref,tool,v)))
    json.dump(res,open('out/tables_3a/scores.json','w'),indent=1)
    kinds=['simple','merged','continued','noline','inpicture','image']
    def mean(xs): xs=[x for x in xs if x is not None]; return sum(xs)/len(xs) if xs else float('nan')
    L=[]
    for v in ('a','b'):
        L.append(f"\n### Cell accuracy, variant ({v}) {'own cell text' if v=='a' else 'text-layer words in cell boxes'} (mean over tables; n tables per kind in header)\n")
        nk={k:len({r['rid'] for r in res if r['kind']==k and r['variant']==v}) for k in kinds}
        L.append('| tool | '+' | '.join(f'{k} ({nk[k]})' for k in kinds)+' | overall mean | table exact | rows ok | cols ok | spans ok | header ok | nums missing | nums changed | nums misplaced | words missing | words dup | s/table |')
        L.append('|'+'---|'*(len(kinds)+13))
        for tn in sorted({r['tool'] for r in res}):
            R=[r for r in res if r['tool']==tn and r['variant']==v]
            cells=[f"{mean([r['cell_acc'] for r in R if r['kind']==k]):.2f}" for k in kinds]
            L.append(f"| {tn} | "+' | '.join(cells)+f" | **{mean([r['cell_acc'] for r in R]):.3f}** | {sum(r['table_exact'] for r in R)}/{len(R)} | {sum(r['rows_ok'] for r in R)} | {sum(r['cols_ok'] for r in R)} | {sum(r['spans_ok'] for r in R)} | {sum(1 for r in R if r['header_ok'])}/{sum(1 for r in R if r['header_ok'] is not None)} | {sum(r['num_missing'] for r in R)} | {sum(r['num_changed'] for r in R)} | {sum(r['num_misplaced'] for r in R)} | {sum(r['words_missing'] for r in R)} | {sum(r['words_dup'] or 0 for r in R)} | {mean([r['runtime_s'] for r in R]):.2f} |")
    open('out/tables_3a/scores.md','w').write('\n'.join(L)); print('\n'.join(L))
if __name__=='__main__': main()
