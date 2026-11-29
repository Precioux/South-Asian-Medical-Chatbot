#!/bin/bash
# Q&A part of the judge fix only: re-judge chunks without a valid verdict, translate, consistency, rebuild.
source "$(dirname "$0")/../jobs/env.sh"
PY=$(cfg offline_python) || exit 1
cd "$ROOT"
say() { echo "$(date '+%F %T') $*" | tee -a logs/offline_run.log; }
say "refix-qa: start"
"$PY" offline/generate_qa.py --quant fp8 --stages judge,translate,build >> logs/qa_refix.log 2>&1 && say "refix-qa: judge+translate+build done" || { say "refix-qa: FAILED"; exit 1; }
"$PY" offline/audit.py --quant fp8 --stages consistency >> logs/audit.log 2>&1 && say "refix-qa: consistency done"
"$PY" offline/generate_qa.py --stages build >> logs/qa_refix.log 2>&1 && say "refix-qa: final build done"
"$PY" offline/normalize_digits.py >> logs/offline_run.log 2>&1 && say "refix-qa: digits done"
say "refix-qa finished"
