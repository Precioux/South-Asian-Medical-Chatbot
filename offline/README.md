# Offline mode

On-phone question answering over the Cambodian clinical-practice guideline in English, Khmer, Lao and Vietnamese,
with no internet connection. The phone carries the guideline translated into each language, a bank of checked
question-answer pairs, and a small search model.

## Method

1. **Translate the guideline.** Each of the 1,022 guideline chunks is translated by SEA-LION-v4-27B-IT (vLLM, FP8).
   Every prompt includes a term list for the chunk's section, so that clinical terms keep their clinical meaning. A
   script mask stops the model from writing letters of other scripts (e.g. Thai in Lao). Rule checks cover numbers,
   number order, comparators, units, negation, drug names, script, loops and cut-off text. A chunk that fails is
   resampled, then sent to a targeted repair step. Whatever still fails is listed for native review.
2. **Check the translations.** A 30% sample is back-translated and scored (chrF++, COMET), and an LLM meaning check
   reads it, with planted errors (canaries) to confirm the check catches them. A mutation test injects known errors
   to measure how often each checker flags them.
3. **Build the question bank.** SEA-LION writes questions with answers and paraphrases for every chunk. Each item
   must quote evidence from its chunk. A judge keeps only supported, self-contained and useful items, and yes/no
   answers that contradict themselves are dropped. Items are then translated with the same checks. Cleaning drops
   meta questions, merges duplicates, and rewrites look-alike questions that have different answers until the model
   can tell them apart.
4. **Check the bank.** The same audit and mutation test as in step 2, here for the bank's translations and its judge.
5. **Search.** Base BGE-M3 proposes 3 sections. Inside the chosen section, a BGE-M3 fine-tuned on the bank ranks the
   stored questions, and bge-reranker-v2-m3 reorders the top 5. The phone shows 3 suggestions with different
   answers plus "None of these", which opens the section page. It never shows a single direct answer, for medical
   caution. An off-topic gate (section score + a logistic classifier) turns away questions the guideline does not
   cover. Weights are tuned on odd sections and reported on even sections, with held-out test queries that never
   leak into the bank.
6. **Validate the search.** 20 expert questions, with LLM rewordings and translations, go through the phone's search.
   SEA-LION grades the shown answers against the expert answer key. The expert questions are a test set only: they
   are never used in a prompt or for tuning.

## Layout

| folder | contents |
|---|---|
| `pipeline.py` | runs every step in order |
| `common.py`, `script_mask.py` | shared paths, file helpers, SEA-LION wrapper, embedding models; the script mask |
| `translation/` | prepare chunks, translate, repair (step 1) |
| `checkers/` | rule checks, audit, COMET, mutation test (steps 2 and 4) |
| `generation/` | question bank generation and cleaning (step 3) |
| `search/` | search and phone flow (`searcher.py`), test queries, fine-tuning, tuning and evaluation, off-topic questions (step 5) |
| `validation/` | expert queries, search and grading (step 6) |
| `data/` | fixed inputs: meaning-check canaries, 57 real out-of-scope questions |
| `extra-experiments/` | variants that were tried and dropped, with results (see its README) |

## Running

```bash
<env python> offline/pipeline.py --list          # the steps
<env python> offline/pipeline.py                 # everything
<env python> offline/pipeline.py --from search   # from a phase or step to the end
<env python> -m offline.search.evaluate          # one step, from the project root
```

The pipeline uses three conda envs, set in `config.yaml` under `env:`: `offline_python` (vLLM, one A100-80GB),
`emb_python` (sentence-transformers) and `comet_python` (COMET). Outputs go to `out/offline/`. Each step resumes
from its cache there, so a stopped run continues where it stopped.
