#!/bin/bash
# runai GPU job (step 3a-3), image python:3.10-bookworm. usage: run_job.sh paddle|mineru
D=/mnt/__USERNAME__/ml/phase2/out/tables_3a3
exec > >(tee "$D/logs/job_$1.log") 2>&1
set -ex -o pipefail
export HOME=/tmp/home HF_HOME=/mnt/__USERNAME__/hf_cache PADDLE_PDX_CACHE_HOME=/mnt/__USERNAME__/hf_cache/paddlex
export HF_HUB_DISABLE_IMPLICIT_TOKEN=1 PIP_CACHE_DIR=/tmp/pipcache PIP_DISABLE_PIP_VERSION_CHECK=1 USE_TF=0
mkdir -p $HOME
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
python3 -m venv /tmp/v && . /tmp/v/bin/activate
pip install -q --upgrade pip
if [ "$1" = paddle ]; then
  pip install -q paddlepaddle-gpu==3.2.1 -i https://www.paddlepaddle.org.cn/packages/stable/cu126/
  pip install -q "paddleocr[doc-parser]"
  # image has no libGL: overwrite cv2 with the headless build of the same version (metadata of the original stays)
  CV=$(pip show opencv-contrib-python | awk '/^Version/{print $2}')
  pip install -q --force-reinstall --no-deps "opencv-contrib-python-headless==$CV"
  pip freeze | grep -iE "paddle|^torch|transformers|opencv|numpy|safetensors"
  python -u $D/jobs/run_paddle.py $D
else
  pip install -q torch==2.8.0 torchvision==0.23.0 "transformers>=4.56,<5" accelerate pillow mineru-vl-utils
  pip freeze | grep -iE "mineru|^torch|transformers|accelerate"
  python -u $D/jobs/run_mineru.py $D
fi
echo JOB_DONE
