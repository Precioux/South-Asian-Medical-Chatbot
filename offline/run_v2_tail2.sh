#!/bin/bash
# Rest of the phase-2 rebuild (2026-12-10), replacing the tail of run_v2_chain.sh and run_v2_fixup.sh so that
# everything that reads the chunk translations runs AFTER the SEA-LION repair:
#   repair -> rebuild translations -> off-topic synthetic questions -> search (re-embed chunk vectors, eval, rerank;
#   the fine-tuned models are kept: they are trained on the bank, not on chunk text) -> gate -> flow -> audit ->
#   expert validation -> checker test.  Pre-repair search outputs: out/offline/search/pre_repair/.
source "$(dirname "$0")/../jobs/env.sh"
PY=$(cfg offline_python) || exit 1
E=$(cfg emb_python) || exit 1
BT=/scratch/__USERNAME__/miniconda3/envs/bt/bin/python
cd "$ROOT"; unset HF_TOKEN; export HF_HUB_OFFLINE=1
say() { echo "$(date '+%F %T') $*" | tee -a logs/offline_run.log; }
step() { local n=$1; shift; say "$n: start"; "$@" >> logs/chain_v2.log 2>&1 && say "$n: done" || { say "$n: FAILED"; return 1; }; }
while kill -0 "$1" 2>/dev/null; do sleep 20; done      # the repair step already running under run_v2_tail.sh
tail -1 logs/offline_run.log | grep -q "translation-repair" && say "translation-repair: done (driver restarted)"
step translation-rebuild "$PY" offline/translate_chunks.py --report || exit 1
step offtopic-gen "$PY" offline/gen_offtopic.py --quant fp8
for m in base ft-all ft-odd; do
  step "search-$m" "$E" offline/search_eval.py --stages embed,eval --model $m || exit 1
  step "search-$m-rerank" "$E" offline/search_eval.py --stages rerank,eval --model $m --rerank
done
for m in ft-all ft-odd; do                               # split mode (base picks the section, ft ranks inside): the chosen setup
  step "search-split-$m" "$E" offline/search_eval.py --stages split_eval --model $m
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
step checker-test "$PY" offline/test_checkers.py --quant fp8
say "tail finished"
