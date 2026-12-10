#!/bin/bash
# Phase-2 rebuild, steps after offline/run_all.sh (chunk translation + Q&A gen/judge/translate), in the order that
# worked on the first corpus: yes/no consistency -> bank build -> clean (merge, rewrite confusables) -> off-topic
# synthetic negatives -> search: base, rerank, ft-all (+ rerank), SPLIT flow, off-topic gate -> audit.
#   bash offline/run_v2_chain.sh <pid of run_all.sh>     Progress: logs/offline_run.log, logs/chain_v2.log
source "$(dirname "$0")/../jobs/env.sh"
PY=$(cfg offline_python) || exit 1
E=$(cfg emb_python) || exit 1
BT=/scratch/__USERNAME__/miniconda3/envs/bt/bin/python
cd "$ROOT"; unset HF_TOKEN; export HF_HUB_OFFLINE=1
say() { echo "$(date '+%F %T') $*" | tee -a logs/offline_run.log; }
step() { local n=$1; shift; say "$n: start"; "$@" >> logs/chain_v2.log 2>&1 && say "$n: done" || { say "$n: FAILED"; return 1; }; }
while kill -0 "$1" 2>/dev/null; do sleep 30; done
[ -s out/offline/qa_bank.jsonl ] || { say "chain: no qa_bank.jsonl, stopping"; exit 1; }
# chunk translations failing the checks added on 2026-12-10 (comparators, number order) are translated again
step redo-translate "$PY" offline/translate_chunks.py --quant fp8 --redo comparators,number_order
step consistency "$PY" offline/audit.py --quant fp8 --stages consistency || exit 1
step qa-build "$PY" offline/generate_qa.py --stages build || exit 1
step digits "$PY" offline/normalize_digits.py
step clean-find "$E" offline/clean_bank.py --stages find || exit 1
step clean-rewrite "$PY" offline/clean_bank.py --stages rewrite,translate --quant fp8 || exit 1
step clean-build "$PY" offline/clean_bank.py --stages build || exit 1
step offtopic-gen "$PY" offline/gen_offtopic.py --quant fp8
step search-base "$E" offline/search_eval.py --stages split,nllb,answers,embed,eval --model base || exit 1
step search-rerank "$E" offline/search_eval.py --stages rerank,eval --model base --rerank
for m in ft-all ft-odd; do
  step "search-$m" "$E" offline/search_eval.py --stages train,embed,eval --model $m
  step "search-$m-rerank" "$E" offline/search_eval.py --stages rerank,eval --model $m --rerank
done
step search-report "$E" offline/search_eval.py --stages report
step offtopic-gate "$E" offline/search_offtopic.py
step flow "$E" offline/search_flow.py --gate ft_sec+clf
step audit "$PY" offline/audit.py --quant fp8 --bank out/offline/qa_bank.clean.jsonl --stages bt
[ -x "$BT" ] && step comet "$BT" offline/comet_scores.py
step audit-report "$PY" offline/audit.py --bank out/offline/qa_bank.clean.jsonl --stages report
# expert validation (TEST ONLY: data/Cambodia_Medicine_AI_Validation_Questions_EN_KM_v1.xlsx, never in training/prompts)
step expert-reword "$PY" offline/reword_expert.py
step expert-retrieve "$E" offline/validate_expert.py
step expert-judge "$PY" offline/judge_expert.py --quant fp8
# do the LLM checkers catch injected errors? (judge + meaning check, with the rule checks side by side)
step checker-test "$PY" offline/test_checkers.py --quant fp8
say "chain finished"
