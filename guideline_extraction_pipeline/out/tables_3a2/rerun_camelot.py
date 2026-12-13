"""3a-2: copy 3a PyMuPDF-lines/Docling outputs; rerun Camelot with the real page height (3a used 792 on A4 pages). New folder only."""
import sys,os,json,time,shutil,traceback
sys.path.insert(0,'out/tables_3a')
import run_tools as R
from common import *
src=open('out/tables_3a/run_tools.py').read()
fn=src[src.index('def t_camelot'):src.index('_dl=None')].replace('def t_camelot(rid,flavor):\n','def t_camelot(rid,flavor):\n    H=PDF[regions()[rid]["page"]-1].rect.height\n').replace('792-',"H-")
exec(fn,R.__dict__)
refs=json.load(open('out/tables_3a/reference_tables.json'))['tables']
for tn in ('pymupdf_lines','docling'): shutil.copytree(f'out/tables_3a/tool_out/{tn}',f'out/tables_3a2/tool_out/{tn}',dirs_exist_ok=True)
for fl in ('lattice','stream'):
    os.makedirs(f'out/tables_3a2/tool_out/camelot_{fl}',exist_ok=True)
    for t in refs:
        rid=t['rid']; t0=time.time(); err=None; cells=[]
        try: cells=R.t_camelot(rid,fl)
        except Exception: err=traceback.format_exc(limit=2)
        rt=time.time()-t0
        if cells: R.words_into_cells(cells,rid)
        json.dump(dict(rid=rid,tool='camelot_'+fl,runtime_s=rt,error=err,cells=cells),open(f'out/tables_3a2/tool_out/camelot_{fl}/{rid}.json','w'),ensure_ascii=False)
