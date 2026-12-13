#!/bin/bash
# runai job, image python:3.10-bookworm. MinerU 2.5 on the image tables, NOTHING downloaded:
# torch/transformers from the senv conda env, mineru-vl-utils and 3 small packages from venvs/mineru25_pkgs (persistent),
# model weights from hf_cache.
D=/mnt/__USERNAME__/ml/phase2/out/tables_v1_work
exec > >(tee -a "$D/logs/job_mineru.log") 2>&1
set -ex -o pipefail
export HOME=/tmp/home HF_HOME=/mnt/__USERNAME__/hf_cache HF_HUB_OFFLINE=1 USE_TF=0 PYTHONNOUSERSITE=1 PYTHONUTF8=1 PYTHONPATH=/mnt/__USERNAME__/venvs/mineru25_pkgs
mkdir -p $HOME; date
PY=/mnt/__USERNAME__/miniconda3/envs/senv/bin/python
$PY -c "import torch,transformers,mineru_vl_utils,importlib.metadata as m; print('torch',torch.__version__,'transformers',transformers.__version__,'mineru-vl-utils',m.version('mineru-vl-utils'),'cuda',torch.cuda.is_available())"
$PY -u $D/jobs/run_mineru.py
date; echo JOB_DONE
