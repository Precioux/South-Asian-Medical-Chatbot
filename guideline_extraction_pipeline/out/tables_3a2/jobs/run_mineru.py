import sys,os,json,time
from PIL import Image
from transformers import AutoProcessor,Qwen2VLForConditionalGeneration
from mineru_vl_utils import MinerUClient
D=sys.argv[1]; out=f'{D}/b_out/mineru25'; os.makedirs(out,exist_ok=True)
M='opendatalab/MinerU2.5-2509-1.2B'
t0=time.time()
model=Qwen2VLForConditionalGeneration.from_pretrained(M,dtype='auto',device_map='auto')
client=MinerUClient(backend='transformers',model=model,processor=AutoProcessor.from_pretrained(M,use_fast=True))
print('load_s',time.time()-t0,'model_revision',getattr(model.config,'_commit_hash',None),flush=True)
for m in json.load(open(f'{D}/crops/manifest.json')):
    rid=m['region_id']; t0=time.time()
    raw=client.content_extract(Image.open(f'{D}/crops/{rid}.png').convert('RGB'),type='table')
    rt=time.time()-t0
    json.dump(dict(rid=rid,runtime_s=rt,raw=raw),open(f'{out}/{rid}.json','w'),ensure_ascii=False)
    print('done',rid,round(rt,1),flush=True)
