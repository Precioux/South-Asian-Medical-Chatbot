#!/bin/bash
# Re-judge the chunks whose judge JSON was invalid, translate their items, consistency, rebuild, re-run embeddings.
source "$(dirname "$0")/../jobs/env.sh"
PY=$(cfg offline_python) || exit 1
E=/scratch/__USERNAME__/miniconda3/envs/emb/bin/python
cd "$ROOT"
say() { echo "$(date '+%F %T') $*" | tee -a logs/offline_run.log; }
say "refix: start"
"$PY" offline/generate_qa.py --quant fp8 --stages judge,translate,build >> logs/qa_refix.log 2>&1 && say "refix: qa done" || { say "refix: qa FAILED"; exit 1; }
"$PY" offline/audit.py --quant fp8 --stages consistency >> logs/audit.log 2>&1 && say "refix: consistency done"
"$PY" offline/generate_qa.py --stages build >> logs/qa_refix.log 2>&1 && say "refix: build done"
"$PY" offline/normalize_digits.py >> logs/offline_run.log 2>&1
mkdir -p out/offline/_tests/embed_v1 && mv out/offline/embed/* out/offline/_tests/embed_v1/ 2>/dev/null
cp out/offline/_tests/embed_v1/nllb.json out/offline/embed/ 2>/dev/null     # NLLB queries cover all items; new ones added below
export HF_HUB_OFFLINE=1
"$E" offline/embed_eval.py --stages data,nllb,embed,eval >> logs/embed.log 2>&1 && say "refix: embed eval done" || say "refix: embed eval FAILED"
"$E" offline/embed_eval2.py >> logs/embed2.log 2>&1 && say "refix: eval2 done"
"$E" offline/embed_eval4.py --models BGE-M3,SEA-LION-Embed-300M >> logs/embed4.log 2>&1 && say "refix: eval4 done"
"$E" offline/embed_section.py >> logs/embed_section.log 2>&1 && say "refix: section done"
"$E" offline/embed_flow.py >> logs/embed_flow.log 2>&1 && say "refix: flow done"
cp out/offline/_tests/embed_v1/quant.json out/offline/embed/ 2>/dev/null
say "refix chain finished"
