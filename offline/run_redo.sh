#!/bin/bash
# After run_all.sh: translate again the chunks whose translation fails a content check (added content, missing
# numbers, cut off, too short, loop) with the stricter prompt, rebuild both outputs (0-9 digits) and the reports.
source "$(dirname "$0")/../jobs/env.sh"
PY=$(cfg offline_python) || exit 1
cd "$ROOT"
say() { echo "$(date '+%F %T') $*" | tee -a logs/offline_run.log; }
while pgrep -f "offline/run_all.sh" >/dev/null; do sleep 60; done
say "redo: start"
"$PY" offline/translate_chunks.py --quant fp8 --redo added_content,numbers,too_short,cut_off,loop >> logs/translate_redo.log 2>&1 \
    && say "redo: done" || say "redo: FAILED (exit $?), see logs/translate_redo.log"
"$PY" offline/generate_qa.py --stages build >> logs/qa_full.log 2>&1 && say "qa build: done"
"$PY" offline/normalize_digits.py >> logs/offline_run.log 2>&1 && say "digits: done"
sed -n 3,8p out/offline/translate/report.md | tee -a logs/offline_run.log
say "redo chain finished"
