#!/bin/bash
# Runs inside a runai GPU job.
# Installs docling, converts data/source.pdf, writes out/docling_raw.json.
set -ex

PROJECT=/mnt/__USERNAME__/ml/phase2
PDF=/mnt/__USERNAME__/ml/data/source.pdf
OUT=$PROJECT/out/docling_raw.json

nvidia-smi --query-gpu=index,name,memory.total --format=csv

mkdir -p "$PROJECT/out"

pip install docling==2.156.0 -q --only-binary :all:

python -u "$PROJECT/run_docling.py"

echo "DONE: $(python -c "import json; d=json.load(open('$OUT')); print(len(d['texts']), 'texts,', len(d['tables']), 'tables,', len(d['pictures']), 'pictures')")"
