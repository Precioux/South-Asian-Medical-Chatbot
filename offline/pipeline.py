#!/usr/bin/env python
"""Reproduce the offline mode end to end: translated guideline, question bank and search, each followed by its checks.

  1 translate            phase-2 chunks -> km/lo/vi, rule checks, targeted repair of what fails
  2 validate-translation audit sample of the chunk translations, checker mutation test
  3 qa                   question bank (generate, judge, translate) -> cleaned bank
  4 validate-qa          audit sample of the bank, judge mutation test
  5 search               held-out test queries, fine-tuned BGE-M3, weights, reranker, off-topic gate
  6 validate-search      the 20 expert questions through the phone's search, graded against the answer key

  translation/  checkers/  generation/  search/  validation/   one folder per part; common.py and script_mask.py are
  shared; data/ holds the fixed inputs (meaning-check canaries, real out-of-scope questions); extra-experiments/
  holds what was tried and dropped.

    <env python> offline/pipeline.py                          # everything
    <env python> offline/pipeline.py --from search            # a phase or a step, to the end
    <env python> offline/pipeline.py --only expert-grade      # one phase or step
    <env python> offline/pipeline.py --list
"""
import argparse, os, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[0] = ROOT                  # run as a file: the root's `pipeline` package, not this file, must be importable
from offline.common import env  # noqa: E402

Q = ["--quant", "fp8"]               # weight-only FP8: same outputs as bf16 on a 40-chunk test, twice the throughput
PHASES = {
    "translate": [
        ("prepare-chunks", "emb", "translation.prepare_chunks", []),
        ("translate-chunks", "llm", "translation.translate_chunks", Q),
        ("repair-translations", "llm", "translation.repair_translations", Q),
        ("rebuild-translations", "llm", "translation.translate_chunks", ["--report"]),
    ],
    "validate-translation": [
        ("audit-chunks", "llm", "checkers.audit", ["--part", "chunks", *Q]),
        ("test-translation-checks", "llm", "checkers.mutation_test", ["--part", "translation", *Q]),
    ],
    "qa": [
        ("generate-qa", "llm", "generation.generate_qa", Q),
        ("clean-find", "emb", "generation.clean_bank", ["--stages", "find"]),
        ("clean-rewrite", "llm", "generation.clean_bank", ["--stages", "rewrite,translate,build", *Q]),
    ],
    "validate-qa": [
        ("audit-qa", "llm", "checkers.audit", ["--part", "qa", *Q]),
        ("audit-comet", "comet", "checkers.audit_comet", []),
        ("audit-report", "llm", "checkers.audit", ["--part", "report"]),
        ("test-judge", "llm", "checkers.mutation_test", ["--part", "judge", *Q]),
    ],
    "search": [
        ("offtopic-questions", "llm", "search.offtopic", Q),
        ("search-data", "emb", "search.data", []),
        ("finetune", "emb", "search.finetune", []),
        ("search-eval", "emb", "search.evaluate", []),
    ],
    "validate-search": [
        ("expert-reword", "llm", "validation.expert_queries", ["--step", "reword"]),
        ("expert-translate", "llm", "validation.expert_queries", ["--step", "translate", *Q]),
        ("expert-search", "emb", "validation.expert_search", []),
        ("expert-grade", "llm", "validation.expert_grade", Q),
    ],
}
STEPS = [(phase, *step) for phase, steps in PHASES.items() for step in steps]
PYTHON = {"llm": "offline_python", "emb": "emb_python", "comet": "comet_python"}


def select(a):
    where = lambda x: [i for i, s in enumerate(STEPS) if x in s[:2]]          # a phase name or a step name
    for x in (a.only, a.start, a.stop):
        if x and not where(x):
            sys.exit(f"unknown phase or step {x!r}; see --list")
    if a.only:
        return [STEPS[i] for i in where(a.only)]
    return STEPS[where(a.start)[0] if a.start else 0: where(a.stop)[-1] + 1 if a.stop else len(STEPS)]


def run(step, kind, module, args):
    try:
        py = env(PYTHON[kind])
    except SystemExit:
        if kind == "comet":
            print(f"skip {step}: config.yaml env.comet_python is not set", flush=True)
            return
        raise
    os.makedirs(os.path.join(ROOT, "logs", "offline"), exist_ok=True)
    log_path = os.path.join(ROOT, "logs", "offline", f"{step}.log")
    cmd = [py, "-m", f"offline.{module}", *args]
    child_env = {k: v for k, v in os.environ.items() if k != "HF_TOKEN"}       # all models are in local caches
    child_env.update(HF_HUB_OFFLINE="1", PYTHONUNBUFFERED="1")
    print(f"{time.strftime('%H:%M:%S')} {step}: {' '.join(cmd[1:])}  (log {os.path.relpath(log_path, ROOT)})", flush=True)
    t = time.time()
    with open(log_path, "a") as log:
        rc = subprocess.run(cmd, cwd=ROOT, env=child_env, stdout=log, stderr=subprocess.STDOUT).returncode
    if rc:
        sys.exit(f"{step} failed (exit {rc}); see {log_path}, then rerun with --from {step}")
    print(f"{time.strftime('%H:%M:%S')} {step}: done in {(time.time() - t) / 60:.1f} min", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from", dest="start", help="first phase or step")
    ap.add_argument("--to", dest="stop", help="last phase or step")
    ap.add_argument("--only", help="one phase or step")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list:
        for phase, steps in PHASES.items():
            print(phase)
            for step, kind, module, args in steps:
                print(f"   {step:24s} {kind:5s} {module} {' '.join(args)}")
        return
    for _, step, kind, module, args in select(a):
        run(step, kind, module, args)


if __name__ == "__main__":
    main()
