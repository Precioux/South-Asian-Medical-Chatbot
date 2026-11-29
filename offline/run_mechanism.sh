#!/bin/bash
# Search mechanism on the cleaned bank, then the audit of new / rewritten items (one GPU, steps in sequence).
#   bash offline/run_mechanism.sh            (waits for offline/clean_bank.py: PID in logs/clean_bank.pid)
# Progress: logs/offline_run.log; details in logs/search_eval.log, logs/audit.log.
source "$(dirname "$0")/../jobs/env.sh"
PY=$(cfg offline_python) || exit 1
E=/scratch/__USERNAME__/miniconda3/envs/emb/bin/python
BT=/scratch/__USERNAME__/miniconda3/envs/bt/bin/python
cd "$ROOT"
unset HF_TOKEN                      # the profile's token has curly quotes; all models are cached
export HF_HUB_OFFLINE=1
say() { echo "$(date '+%F %T') $*" | tee -a logs/offline_run.log; }
[ -f logs/clean_bank.pid ] && while kill -0 "$(cat logs/clean_bank.pid)" 2>/dev/null; do sleep 30; done
[ -s out/offline/qa_bank.clean.jsonl ] || { say "mechanism: no clean bank, stopping"; exit 1; }
say "mechanism: start"
S() { "$E" offline/search_eval.py "$@" >> logs/search_eval.log 2>&1; }
S --stages split,nllb,answers,embed,eval --model base && say "search: base done" || { say "search: base FAILED"; exit 1; }
S --stages rerank,eval --model base --rerank && say "search: rerank done" || say "search: rerank FAILED"
for m in ft-all ft-odd; do
    S --stages train,embed,eval --model $m && say "search: $m done" || say "search: $m FAILED"
done
S --stages report && say "search: report written (out/offline/search/report.md)"
"$PY" offline/audit.py --quant fp8 --bank out/offline/qa_bank.clean.jsonl --add-new --stages bt >> logs/audit.log 2>&1 \
    && say "audit (new + rewritten): bt + meaning check done" || say "audit FAILED"
[ -x "$BT" ] && "$BT" offline/comet_scores.py >> logs/audit.log 2>&1 && say "comet: done"
"$PY" offline/audit.py --bank out/offline/qa_bank.clean.jsonl --add-new --stages report >> logs/audit.log 2>&1 && say "audit report: done"
say "mechanism chain finished"
