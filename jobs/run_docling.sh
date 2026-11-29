#!/bin/bash
# Runs inside a runai GPU job: converts data/source.pdf -> output.json with Docling.
# The file is written to a temp dir and moved into place in one step, because the
# Qwen extraction jobs start as soon as output.json exists.
set -ex
source "$(dirname "$0")/env.sh"
PY=$(cfg python); HF_HOME=$(cfg hf_home); export HF_HOME; DOCLING_PP=$(cfg docling_pythonpath)
cd "$ROOT"
TMP=docling_tmp
mkdir -p $TMP
nvidia-smi --query-gpu=index,name,memory.total --format=csv
export PYTHONPATH="$DOCLING_PP" PYTHONNOUSERSITE=1
time "$PY" -s -m docling.cli.main data/source.pdf --to json --output $TMP \
    --device cuda --num-threads 16 -v
mv $TMP/source.json output.json.part && mv output.json.part output.json
echo "DONE: $("$PY" -c "import json;print(len(json.load(open(\"output.json\"))[\"tables\"]))") tables"
