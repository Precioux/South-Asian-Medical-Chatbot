#!/bin/bash
# After offline/run_all.sh: yes/no consistency + 30% back-translation audit (GPU, SEA-LION), Q&A bank rebuilt without
# inconsistent items, COMET in the separate `bt` env, digit/number report, audit report.
source "$(dirname "$0")/../jobs/env.sh"
PY=$(cfg offline_python) || exit 1
BT=/scratch/__USERNAME__/miniconda3/envs/bt/bin/python
cd "$ROOT"
say() { echo "$(date '+%F %T') $*" | tee -a logs/offline_run.log; }
while pgrep -f "bash offline/run_all.sh" >/dev/null; do sleep 60; done
say "audit: start"
for attempt in 1 2; do
    "$PY" offline/audit.py --quant fp8 --stages consistency,bt >> logs/audit.log 2>&1 && { say "audit: consistency + bt done"; break; }
    say "audit: attempt $attempt failed"; sleep 60
done
"$PY" offline/generate_qa.py --stages build >> logs/qa_full.log 2>&1 && say "qa build (inconsistent items dropped): done"
"$PY" offline/normalize_digits.py >> logs/offline_run.log 2>&1 && say "digits: done"
if [ -x "$BT" ]; then "$BT" offline/comet_scores.py >> logs/audit.log 2>&1 && say "comet: done" || say "comet: FAILED"; else say "comet: bt env missing, skipped"; fi
"$PY" offline/audit.py --stages report >> logs/audit.log 2>&1 && say "audit report: done"
say "audit chain finished"
