import sys,os,json,time,glob
from paddleocr import PaddleOCRVL
D=sys.argv[1]; out=f'{D}/b_out/paddleocr_vl'; os.makedirs(out,exist_ok=True)
t0=time.time(); pipe=PaddleOCRVL(use_layout_detection=False); print('load_s',time.time()-t0,flush=True)
for m in json.load(open(f'{D}/crops/manifest.json')):
    rid=m['region_id']; t0=time.time()
    res=list(pipe.predict(f'{D}/crops/{rid}.png',use_layout_detection=False,prompt_label='table'))
    rt=time.time()-t0
    raw=res[0].json
    json.dump(dict(rid=rid,runtime_s=rt,raw=raw,markdown=res[0].markdown.get('markdown_texts')),open(f'{out}/{rid}.json','w'),ensure_ascii=False,default=str)
    print('done',rid,round(rt,1),flush=True)
