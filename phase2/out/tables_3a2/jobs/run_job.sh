#!/bin/bash
# runai GPU job (step 3a-2 Part B). usage: run_job.sh paddle|mineru
D=/mnt/__USERNAME__/ml/phase2/out/tables_3a2
exec > >(tee "$D/jobs/job_$1.log") 2>&1
set -x
export HF_HOME=/mnt/__USERNAME__/hf_cache PADDLE_PDX_CACHE_HOME=/mnt/__USERNAME__/hf_cache/paddlex
export PIP_CACHE_DIR=/tmp/pipcache USE_TF=0 PYTHONNOUSERSITE=1
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
apt-get update -qq && apt-get install -y -qq libgl1 libglib2.0-0 libgomp1 ca-certificates >/dev/null
/mnt/__USERNAME__/miniconda3/envs/senv/bin/python -m venv /tmp/v && . /tmp/v/bin/activate
pip install -q --upgrade pip
if [ "$1" = paddle ]; then
  pip install -q paddlepaddle-gpu==3.2.1 -i https://www.paddlepaddle.org.cn/packages/stable/cu126/
  pip install -q "paddleocr[doc-parser]"
  pip freeze | grep -iE "paddle|^torch|transformers|opencv|numpy" 
  python -u $D/jobs/run_paddle.py $D
else
  pip install -q torch==2.8.0 torchvision==0.23.0 "transformers>=4.56,<5" accelerate pillow mineru-vl-utils
  pip freeze | grep -iE "mineru|^torch|transformers|accelerate"
  python -u $D/jobs/run_mineru.py $D
fi
echo "EXIT $?"
