#!/bin/bash
# After run_mechanism.sh (GPU free): wider rerank grid on base, fine-tuned BGE-M3 (ft-all, ft-odd) + rerank, report.
cd "$(dirname "$0")/.."
E=/scratch/__USERNAME__/miniconda3/envs/emb/bin/python
unset HF_TOKEN; export HF_HUB_OFFLINE=1
say() { echo "$(date '+%F %T') $*" | tee -a logs/offline_run.log; }
while kill -0 "$(cat logs/run_mechanism.pid)" 2>/dev/null; do sleep 30; done
S() { "$E" offline/search_eval.py "$@" >> logs/search_eval.log 2>&1; }
S --stages eval --model base --rerank && say "search: base rerank (wider rho) done"
for m in ft-all ft-odd; do
    S --stages train,embed,eval --model $m && S --stages rerank,eval --model $m --rerank && say "search: $m done" || say "search: $m FAILED"
done
S --stages report && say "search: report written"
