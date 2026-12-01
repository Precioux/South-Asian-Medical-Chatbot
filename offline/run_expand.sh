#!/bin/bash
# Grow the Q&A bank by ~10k checked items in batches of ~1k (offline/expand_bank.py; resumable). PID: logs/expand.pid
#   bash offline/run_expand.sh [--target 10000]
source "$(dirname "$0")/../jobs/env.sh"
PY=$(cfg offline_python) || exit 1
cd "$ROOT"; mkdir -p logs
unset HF_TOKEN                                   # its value has curly quotes (UnicodeEncodeError)
echo $$ > logs/expand.pid
say() { echo "$(date '+%F %T') $*" | tee -a logs/expand_bank.log; }
for attempt in 1 2 3; do
    say "attempt $attempt"
    "$PY" offline/expand_bank.py --quant fp8 "$@" >> logs/expand_bank.log 2>&1 && { say "EXPAND DONE"; exit 0; }
    say "exit $?; retrying in 60 s"; sleep 60          # let the GPU memory free up; batches resume from their cache
done
say "EXPAND FAILED 3 times"; exit 1
