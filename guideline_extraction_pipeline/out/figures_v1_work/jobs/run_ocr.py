"""MinerU 2.5, OCR only (content_extract type='text') on every picture crop."""
import json,time,os
from PIL import Image
from transformers import AutoProcessor,Qwen2VLForConditionalGeneration
from mineru_vl_utils import MinerUClient
D='/mnt/__USERNAME__/ml/phase2/out/figures_v1_work'; M='opendatalab/MinerU2.5-2509-1.2B'
model=Qwen2VLForConditionalGeneration.from_pretrained(M,dtype='auto',device_map='auto')
client=MinerUClient(backend='transformers',model=model,processor=AutoProcessor.from_pretrained(M,use_fast=True))
print('model_revision',getattr(model.config,'_commit_hash',None),flush=True)
for m in json.load(open(f'{D}/manifest.json')):
    rid=m['region_id']; out=f'{D}/ocr/{rid}.json'
    if os.path.exists(out): continue
    t0=time.time()
    try: raw=client.content_extract(Image.open(f'{D}/crops/{rid}.png').convert('RGB'),type='text'); err=None
    except Exception as e: raw=None; err=repr(e)
    json.dump(dict(rid=rid,runtime_s=time.time()-t0,text=raw,error=err),open(out,'w'),ensure_ascii=False)
    print('done',rid,round(time.time()-t0,1),flush=True)
