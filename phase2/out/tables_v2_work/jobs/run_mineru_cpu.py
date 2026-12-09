import sys,os,json,time
from PIL import Image
from transformers import AutoProcessor,Qwen2VLForConditionalGeneration
from mineru_vl_utils import MinerUClient
D='/mnt/__STORAGE__/scratch/__USERNAME__/ml/phase2/out/tables_v2_work'; M='opendatalab/MinerU2.5-2509-1.2B'
model=Qwen2VLForConditionalGeneration.from_pretrained(M,dtype='float32' if __import__('os').environ.get('CPU') else 'auto',device_map='cpu' if __import__('os').environ.get('CPU') else 'auto')
client=MinerUClient(backend='transformers',model=model,processor=AutoProcessor.from_pretrained(M,use_fast=True))
print('model_revision',getattr(model.config,'_commit_hash',None),flush=True)
for m in json.load(open(f'{D}/img_crops/manifest.json')):
    rid=m['region_id']; t0=time.time()
    raw=client.content_extract(Image.open(f'{D}/img_crops/{rid}.png').convert('RGB'),type='table')
    json.dump(dict(rid=rid,runtime_s=time.time()-t0,raw=raw),open(f'{D}/mineru_raw/{rid}.json','w'),ensure_ascii=False)
    print('done',rid,flush=True)
