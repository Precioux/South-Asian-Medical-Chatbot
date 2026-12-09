#!/bin/bash
D=/mnt/__USERNAME__/ml/phase2/out/tables_3a3
exec > >(tee "$D/logs/test.log") 2>&1
id; nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
head -c 300 /etc/os-release; echo; ldd --version | head -1
/mnt/__USERNAME__/miniconda3/envs/senv/bin/python -c "import sys;print(sys.version)"
ldconfig -p | grep -E "libGL\.so|libglib-2|libgomp|libcuda" ; echo "---"
ls /mnt/__USERNAME__/hf_cache/hub | head -3
curl -sI https://pypi.org/simple/ 2>&1 | head -1; which curl wget git
touch $D/logs/write_ok && echo write_ok
echo TEST_DONE
