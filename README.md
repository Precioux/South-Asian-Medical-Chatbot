# South Asian Medical Chatbot

A question-answering assistant for health workers, built on the Cambodian Ministry of Health **Clinical Practice
Guidelines for Medicine, Part 1** (Emergency + Cardiology, 474-page PDF), in English, Khmer, Lao and Vietnamese.
It has two modes:

- **Online chat:** a language model answers from retrieved guideline passages, and code checks every claim against
  its source before the answer is shown.
- **Offline phone search:** no model generates text. The phone matches the question against a bank of checked
  question-answer pairs and shows the closest stored questions, with their answers and page citations.

**No clinician has reviewed any of this content.** Every check is automatic or done by a model.

## How the parts fit together

```
data/source.pdf  (not in git)
   │
   ▼
guideline_extraction_pipeline/        PDF → 1,215 chunks, each linked to its page and box; 39 errata
   │  out/handoff_part2/chunks_v10_256.jsonl
   ▼
offline/                              (GPU) translate chunks → question bank → search → checks
   │  out/offline/  chunks_256.translated.jsonl (1,022 chunks × en/km/lo/vi), qa_bank.clean.jsonl (5,445 items)
   ▼
app/scripts/build_data.py             → app/data/corpus/
   ▼
app/                                  web app + API: online chat and offline phone search (run_mac.sh)

run_pipeline.py + pipeline/           the first extraction pipeline (NLLB, 1,626 chunks); superseded for the app,
                                      still read by the translation experiments in scripts/
```

Every arrow's output is committed, so you can start at any step without rerunning the ones before it.

## Results at a glance

| What | Result | Full report |
|---|---|---|
| Guideline chunks | 1,215 chunks (779 text, 259 table, 177 figure); 39 places where the printed guideline itself looks wrong | `guideline_extraction_pipeline/out/handoff_part2/README.md` |
| Chunk accuracy | 7 of 100 sampled chunks wrong (7.0%, 95% CI 3.4–13.7%); two blind model passes, on chunks v3 | `guideline_extraction_pipeline/out/accuracy_sample_v3/score_output.txt` |
| Chunks used by the offline mode and the app | 1,022 (figures, image-only tables and front matter dropped) | `out/phase2/chunks_256.jsonl` |
| Chunk translation (Gemma-SEA-LION-v4-27B-IT) | pass every rule check: Khmer 94.8%, Lao 96.7%, Vietnamese 97.1%; 117 chunk-language pairs listed for native review | `out/offline/translate/report.md` |
| Translation audit (30% sample) | chunk back-translation chrF++: km 70.5, lo 72.3, vi 75.4; COMET 0.860, 0.863, 0.859 | `out/offline/audit/report.md` |
| Question bank | 7,590 items generated → 5,752 kept by the checks → 5,445 after cleaning, in all 4 languages | `out/offline/qa/report.md`, `out/offline/clean/report.md` |
| Do the checkers catch errors? | the Q&A judge flags 96% of flipped comparators, 87% of changed numbers, 23% of dropped sentences, and 2% of correct items | `out/offline/checker_test/report.md` |
| Offline search, held-out questions (even sections) | right section among 3 and right answer among 3 questions, in-bank questions: en 0.973, km 0.962, lo 0.959, vi 0.972 (fine-tuned model inside the section); 0.944, 0.926, 0.927, 0.945 with base BGE-M3 only, which is what the app ships | `out/offline/search/report.md` |
| Same, questions reworded by NLLB | en 0.882, km 0.768, lo 0.834, vi 0.907 (fine-tuned) | `out/offline/search/report.md` |
| Off-topic gate (English) | rejects 0.6% of in-scope questions and 54% of 57 real out-of-scope questions | `out/offline/search/flow.md`, `offtopic.md` |
| First pipeline | all 6,362 numbers and 245 symbols of the PDF text layer kept; 1,626 chunks (256 tokens) / 905 (512) | `out/pipeline/pipeline_report.md` |

The machine-translation benchmarks are listed under [Experiments](#experiments).

## Repository map

| Path | What it is | More detail |
|---|---|---|
| `guideline_extraction_pipeline/` | Current PDF extraction: layout, text, tables, figures, chunks, errata, tests | [its README](guideline_extraction_pipeline/README.md), `archive/WORKLOG.md` |
| `offline/` | Translation, question bank, search, and their checks | [its README](offline/README.md), [extra-experiments](offline/extra-experiments/README.md) |
| `app/` | The web app and API (Starlette + uvicorn; plain JavaScript front end, installable on phones) | the header of `app/run_mac.sh`, `app/web/DESIGN.md` |
| `run_pipeline.py`, `pipeline/`, `build_unified.py`, `verify_output.py`, `merge_sources.py` | First extraction pipeline | [pipeline/README.md](pipeline/README.md) |
| `scripts/`, `notebooks/`, `mt_safety_test.py` | Translation and retrieval experiments | [Experiments](#experiments) |
| `jobs/` | GPU job scripts for the cluster (runai) | |
| `config.yaml` | Every setting, plus machine-specific paths under `env:` | [Setup](#setup) |
| `out/` | Results and reports; `out/figures/` holds figures that used to sit in the repo root | |
| `data/` | Only `medical_glossary.json` is in git; see [Data that is not in the repo](#data-that-is-not-in-the-repo) | |

## Setup

What you need depends on what you run:

| To do this | You need |
|---|---|
| [Check the committed results](#1-check-the-committed-results-cpu-a-few-minutes) | Python 3.10+ with PyYAML |
| [Run the app](#2-run-the-app) | Python 3.10+; a Mac (Apple silicon) for the built-in chat model, or any machine with an OpenAI-compatible model server |
| [Rerun the offline mode](#3-rerun-the-offline-mode-gpu) | one 80 GB GPU (A100-80GB was used), three Python envs, the models below |
| [Rebuild the guideline chunks](#4-rebuild-the-guideline-chunks) | the source PDF, the `senv` env, a BGE-M3 tokenizer |
| [Rerun the first pipeline](#5-rerun-the-first-pipeline) | the source PDF and other cluster-only inputs, the `senv` env, a GPU for stage 1 |

### Python environments

There is no lock file for the research code in git. The `senv` conda env was described in `environment.yml`, one
folder above the repo on the cluster, and that file was never committed. These are the versions that were recorded:

| Env (key in `config.yaml`) | Used for | Packages |
|---|---|---|
| `senv`, set as `env.python` | `run_pipeline.py`, `guideline_extraction_pipeline/`, `scripts/`, `notebooks/` | Python 3.10.18, PyMuPDF 1.28.2 (pin it: word boxes and glyph decoding depend on it), Pillow 12.1.0, transformers 4.50.0, torch 2.8.0, sacrebleu, PyYAML |
| `env.offline_python` | offline steps marked `llm` | vLLM with the V1 engine's custom logits processors and `StructuredOutputsParams`, PyYAML. The exact version was not recorded. |
| `env.emb_python` | offline steps marked `emb` | sentence-transformers, torch, scikit-learn, numpy, transformers, PyYAML. Versions not recorded. |
| `env.comet_python` | `offline/checkers/audit_comet.py` only | unbabel-comet (it pins its own torch). Leave the key empty to skip this step. |
| `app/.venv` | the app | created by `app/run_mac.sh` from `app/requirements*.txt` (last tested with Python 3.13.2) |

### `config.yaml` → `env:`

The `env:` section holds machine-specific paths and has no defaults: anything that needs an empty key stops with
`config.yaml: set env.<key>`. Relative paths are resolved against the project root. Python scripts read it with
`pipeline.common.env()`, shell scripts in `jobs/` with `jobs/env.sh`.

| Key | Used by |
|---|---|
| `hf_home` | Hugging Face cache for the first pipeline, and for `bge-reranker-v2-m3` in `offline/` |
| `hf_shared_cache` | Hugging Face cache for `bge-m3`, `nllb-200-3.3B` and COMET in `offline/` (can be the same folder as `hf_home`) |
| `models_dir` | Local model folders: `Gemma-SEA-LION-v4-27B-IT`, `Llama-3.1-8B-Instruct` (offline), `Qwen3-VL-8B-Instruct`, `qwen2-vl-72b` (old extraction scripts) |
| `python`, `offline_python`, `emb_python`, `comet_python` | The environments above |
| `tesseract`, `docling_pythonpath`, `mmore_pythonpath` | Old extraction scripts and jobs |
| `submit_script`, `container_project_dir`, `runai_*` | GPU jobs on the runai cluster |

Values containing `__USERNAME__` are placeholders. Replace them with your own paths.

### Models

The offline pipeline runs with `HF_HUB_OFFLINE=1`, so download the models first:

```bash
export HF_HOME=<env.hf_shared_cache>          # bge-m3, nllb-3.3B, COMET
huggingface-cli download BAAI/bge-m3
huggingface-cli download facebook/nllb-200-3.3B
huggingface-cli download Unbabel/wmt22-comet-da
huggingface-cli download xlm-roberta-large
export HF_HOME=<env.hf_home>                  # reranker; NLLB-1.3B for the first pipeline and MT tests
huggingface-cli download BAAI/bge-reranker-v2-m3
huggingface-cli download facebook/nllb-200-1.3B
huggingface-cli download aisingapore/Gemma-SEA-LION-v4-27B-IT --local-dir <env.models_dir>/Gemma-SEA-LION-v4-27B-IT
huggingface-cli download meta-llama/Llama-3.1-8B-Instruct     --local-dir <env.models_dir>/Llama-3.1-8B-Instruct   # gated: accept the licence first
```

The app downloads its own models (BGE-M3, the reranker, the chat model and, with `PHONE=1`, the compressed BGE-M3
for phones).

### Data that is not in the repo

| File | Needed for | Notes |
|---|---|---|
| `data/source.pdf` | Rebuilding chunks (both extraction pipelines) | The guideline PDF: 474 pages, about 31 MB. Ask the project team. |
| `data/Cambodia_Medicine_AI_Validation_Questions_EN_KM_v1.xlsx` | Offline phase `validate-search` only | The 20 expert test questions and their answer key. Kept private as a test set, and its outputs (`out/offline/validation/`) are not committed either. |
| `pages/page_NNNN.png`, `ocr/output.json`, `out/mmore/mmore_output.json`, `out/chandra_pages.jsonl` | First pipeline, stages 2–5 | Page renders at 200 DPI and raw Docling, mmore and Chandra OCR outputs, made by the jobs in `jobs/`. They are on the cluster. |
| `data/flores200/`, `data/khmer-medical-qa/`, raw glossary PDFs | Translation and retrieval notebooks | Third-party datasets |
| Image crops (`out/images/`) and large pipeline outputs (`out/pipeline/stage2_extract/unified_output.jsonl`, `stage3_verify/`, `stage5_validate/chunks_preview.html`) | Nothing: they are regenerated | Too large for git; see `.gitignore` |

The full list of frozen inputs the first pipeline reads is under `inputs:` in `config.yaml`.

## Reproduce

### 1. Check the committed results (CPU, a few minutes)

These checks need no GPU, no PDF and no models. Each one rebuilds a committed output from its committed inputs.
All of them were run on 2026-12-17 and gave the results shown. Run them from the project root with Python 3.10+ and
PyYAML.

**a. The handoff folder matches its manifest.**

```bash
cd guideline_extraction_pipeline/out/handoff_part2
python - <<'EOF'
import csv, hashlib
rows = list(csv.DictReader(open("MANIFEST.csv")))
bad = [r["path"] for r in rows if hashlib.sha256(open(r["path"], "rb").read()).hexdigest() != r["sha256"]]
print(len(rows), "files,", len(bad), "mismatches")
EOF
cd -
```

Expected: `176 files, 0 mismatches`.

**b. A guideline extraction step rebuilds byte for byte.**

```bash
cd guideline_extraction_pipeline
D=$(mktemp -d) && python out/fix_v11_work/apply11.py "$D"
cmp "$D/map_filled_v6.jsonl" out/map_filled_v6.jsonl && cmp "$D/tables_v7.jsonl" out/tables_v7.jsonl && echo identical
cd -
```

Expected: `identical`. The same pattern works for the other steps that take an output folder (see its
[README](guideline_extraction_pipeline/README.md), section 4).

**c. The 1,215 handoff chunks become the 1,022 offline chunks.**

```bash
python -m offline.translation.prepare_chunks
git diff --stat --exit-code out/phase2/chunks_256.jsonl && echo identical
```

Expected: `1022 chunks kept; dropped {'front_matter': 10, 'figure': 177, 'image_only': 6}`, then `identical`.

**d. The translated chunks rebuild from the committed model outputs.** `--report` reapplies the cached SEA-LION
translations and the review fixes, then reruns every rule check, without a GPU (about 1 minute).

```bash
python -m offline.translation.translate_chunks --report
git diff --stat out/offline/
git checkout -- out/offline/            # put the committed files back
```

Expected: every count in `out/offline/translate/report.md` is unchanged (969 / 988 / 992 chunks pass, 117 for
review), and the translated text of all 1,022 chunks is identical. `git diff` still shows changes, because the
committed files were written by a slightly older version of the report code: it stored an `extra_numbers` count
per language, and the report's wording differs.

**e. The app's data rebuilds from `out/offline/`.**

```bash
cd app
python scripts/build_data.py --repo ..
git status --short data
cd -
```

Expected: `chunks 1022  bank 5445 ...` and `chunks with errata: 68`. The only changed file is
`data/corpus/source.json`, which records the repo folder name and the current commit.

### 2. Run the app

On a Mac (Apple silicon, so the chat model runs locally with MLX):

```bash
cd app
bash run_mac.sh
```

Then open http://localhost:8000. The first run creates `app/.venv`, installs the requirements, computes BGE-M3
vectors for about 45,000 texts (5–30 minutes), builds the search index and the phones' offline packs, downloads the
chat model `mlx-community/Qwen3-4B-Instruct-2507-4bit` (about 2.3 GB) and starts the server. Later runs reuse all of
this. Stop it with Ctrl+C.

| Option | Effect |
|---|---|
| `LEXICAL=1 bash run_mac.sh` | Skips the neural models: word-based search only, fastest start |
| `SEALION=1 bash run_mac.sh` | Chat uses AI Singapore's SEA-LION API (best for Khmer, Lao and Vietnamese). It asks for your API key and never shows or logs it. |
| `LLM_BASE_URL=... LLM_MODEL=... LLM_API_KEY=... bash run_mac.sh` | Chat uses any OpenAI-compatible server (vLLM, llama.cpp, Ollama, ...) |
| `TUNNEL=1 bash run_mac.sh` | An https address for testing the installable app on a phone (needs `brew install cloudflared`) |
| `PHONE=1 TUNNEL=1 bash run_mac.sh` | Also prepares the search model phones download for offline use (compressed BGE-M3, about 0.6 GB) |
| `OFFLINE=1 bash run_mac.sh` | Also computes the vectors for the offline search in Khmer, Lao and Vietnamese (20–40 minutes, once) |
| `PORT=8010 bash run_mac.sh` | Another port |

The script also works on Linux. Without Apple silicon there is no built-in chat model: set `LLM_BASE_URL`, or use
the search alone.

Check that it runs:

```bash
curl -s http://localhost:8000/api/health
```

Expected: `"chunks":1022`, `"bank_items_served":5381` (64 items are held back by the serving checks) and
`"sections":51`. The API endpoints are listed at the top of `app/service/server.py`. Questions are logged to
`app/logs/` (git-ignored); set `LOG_QUERIES=0` to turn this off.

### 3. Rerun the offline mode (GPU)

The six phases and their steps:

```bash
python offline/pipeline.py --list
```

| Phase | What it does | Main outputs |
|---|---|---|
| `translate` | Chunks → Khmer, Lao, Vietnamese with section term lists, rule checks, targeted repair | `out/offline/chunks_256.translated.jsonl`, `translate/report.md` |
| `validate-translation` | Back-translation + meaning-check audit of a 30% sample; checker mutation test | `audit/`, `checker_test/report.md` |
| `qa` | Question bank: generate, judge, translate, clean | `qa_bank.clean.jsonl`, `qa/report.md`, `clean/report.md` |
| `validate-qa` | Same audit for the bank, COMET scores, judge mutation test | `audit/report.md`, `checker_test/report.md` |
| `search` | Synthetic off-topic questions, held-out test queries, BGE-M3 fine-tuning, weight tuning, evaluation | `search/report.md`, `flow.md`, `offtopic.md` |
| `validate-search` | The 20 expert questions through the phone's search, graded against the answer key | `out/offline/validation/` (needs the private spreadsheet) |

The launcher needs only Python and PyYAML. It runs each step with the env named in `config.yaml` (`llm` →
`offline_python`, `emb` → `emb_python`, `comet` → `comet_python`) and writes a log per step to `logs/offline/`.

```bash
python offline/pipeline.py --to search            # everything except the expert validation
python offline/pipeline.py --from finetune        # from a step or phase to the end
python offline/pipeline.py --only search-eval     # one step or phase
```

**Every step resumes from its cache in `out/offline/`, and those caches are committed.** On a fresh clone, the
model-calling steps therefore find their work done and reuse the committed outputs. Only what git does not store
gets computed, for example the fine-tuned model `out/offline/search/model.ft-all/` and the vectors (`*.npy`). To
regenerate everything from scratch, move the committed results aside first and compare afterwards:

```bash
mv out/offline out/offline.committed
python offline/pipeline.py --to search
diff out/offline.committed/translate/report.md out/offline/translate/report.md
```

Expect close but not identical numbers: language-model outputs change with the GPU, the vLLM version and the
sampling. Every split, sample and tuning step uses seed 0. Weights are tuned on odd sections and reported on even
sections.

### 4. Rebuild the guideline chunks

Follow [guideline_extraction_pipeline/README.md](guideline_extraction_pipeline/README.md). In short:

- Put the PDF at `data/source.pdf`, use the `senv` environment, and set `BGE_M3_DIR` to a `BAAI/bge-m3` snapshot
  folder that holds `tokenizer.json` (only the chunk steps need it).
- Run every script from `guideline_extraction_pipeline/`, in the order of its section 3.
- The GPU, OCR and Claude outputs that the steps read are committed, so no GPU is needed.
- The builders never overwrite a committed file. Give them an output folder and compare, as in check 1b.

### 5. Rerun the first pipeline

See [pipeline/README.md](pipeline/README.md) for what each stage does. Fill in `env:` in `config.yaml`, then put the
cluster-only inputs in place (see [Data that is not in the repo](#data-that-is-not-in-the-repo)):

```bash
python run_pipeline.py                            # all stages; stages already done are skipped
python run_pipeline.py --from extract --force     # stages 2-5 even if done: CPU, about 1.5 minutes
python run_pipeline.py --from chunk               # chunk + validate only
python run_pipeline.py --to translate             # stage 1 only
python run_pipeline.py --report                   # only rewrite out/pipeline/pipeline_report.md
```

Run it with the `senv` Python (`env.python`). Models are loaded offline from the Hugging Face cache in `env.hf_home`.
Stage 1 (NLLB translation) refuses to run without CUDA, so no model code runs on the cluster's login node; stages
2–5 are CPU-only and run on the login node. On the cluster, stage 1 runs as a runai job:

```bash
bash <env.submit_script> h200 pipeline-translate "<env.container_project_dir>/run_pipeline.py --to translate" 1 8
runai logs pipeline-translate -f
```

Stage 3 stops if any of the 6,362 numbers or 245 symbols of the text layer is missing, and stage 5 stops if any
check fails. `out/pipeline/pipeline_report.md` is rewritten after every run.

## Experiments

These scripts and notebooks informed the model choices. They run in `senv`, most of them on a GPU. Scripts resolve
paths against the project root, and notebooks change to it in their first cell.

| Script / notebook | What it tests | Results |
|---|---|---|
| `notebooks/nllb_full_benchmark.ipynb` | NLLB-200 600M vs 1.3B: FLORES-200 Khmer/Lao/Vietnamese → English, query and document translation for retrieval | `out/nllb_benchmark_results.json` |
| `mt_safety_test.py` | English → Khmer/Lao/Vietnamese with NLLB-1.3B on 50 guideline chunks: numbers, negations, drug names, units, back-translation (`--variant fixed` adds the pre/post-processing the first pipeline uses) | `out/mt_safety/REPORT.md` |
| `scripts/build_glossary.py`, `glossary_mt.py`, `ocr_glossary.py`, `tess_glossary.py` | OCR of the MOH English–Lao medical glossary; NLLB with glossary terms and drug names protected by placeholders | `out/glossary_mt/`, `out/mt_safety/` |
| `scripts/translation_agent.py` | NLLB-1.3B vs small LLMs as translation agents (Llama-2-7B, Llama-3.1-8B, Gemma-3-4B, Qwen3-VL-8B text-only, SEA-LION-v4-27B): BLEU, chrF++, COMET, numbers kept, loops, speed | `out/translation_agent_report.md`, `out/translation_agent_results.json`, `out/translation_agent_bleu.png` |
| `scripts/reverse_translation.py` | English → Khmer/Lao/Vietnamese on 100 random chunks: NLLB-1.3B vs Qwen3-VL-8B vs SEA-LION-v4-27B; checks (numbers, negation, drugs, units, script, loops) and round-trip chrF++/COMET, with NLLB and SEA-LION as back-translators | `out/reverse_mt_report.md`, `out/reverse_mt_results.json`, `out/reverse_mt.png`, `out/reverse_mt/` (not in git) |
| `notebooks/translation_results.ipynb` | All translation results in one place: the rows above (FLORES-200, MT safety, glossary, translation agents, reverse translation) plus a final NLLB vs Qwen3-VL-8B vs SEA-LION comparison in both directions. Reads saved results only, so it runs on a CPU (the cluster's login node). | `out/translation_final_comparison.png` |
| `notebooks/crosslingual_*.ipynb` | Cross-lingual retrieval with BGE-M3 and other embedders: Khmer medical questions vs English answers | `out/xling_*` |
| `scripts/fill_gaps.py`, `extract_pages.py`, `describe_images.py`, `merge_sources.py` | Earlier extraction steps: VLM gap filling, page and table extraction, Qwen3-VL figure descriptions, the mmore-based merge | `out/` |
| `offline/extra-experiments/` | Search, gate, embedder and prompt variants that were tried and dropped | [its README](offline/extra-experiments/README.md) |

## Known issues

- **`out/mt_safety/REPORT.md` and `out/mt_safety/report.md` are both tracked.** On macOS's default case-insensitive
  disk they are the same file, so git always shows one of them as modified. Rename one of them to fix this.
- **No script in the repo writes `out/offline/digits_report.md`** (the digit and decimal check of the translations).
  Treat it as a record, not something you can rerun.
- **Package versions of the GPU environments were not recorded** (vLLM, sentence-transformers, COMET). Numbers from
  a rerun will be close to the committed ones, not identical.
- **The expert validation (`validate-search`) cannot be rerun from the repo.** Its questions and answer key are a
  private test set.
- Job scripts and some paths in `guideline_extraction_pipeline/` contain cluster placeholders (`__STORAGE__`,
  `__USERNAME__`, `__UID__`, `__GID__`, `__IMAGE__`). That folder was called `phase2/` while it was built, and its
  job scripts, docstrings and work log still use that name.

## Limits

- No clinician has reviewed the chunks, the translations, the question bank or the answers. Every error rate here
  is a model's judgement of faithfulness to the printed page.
- `out/offline/translate/report.md` lists 117 chunk translations, and `out/offline/audit/report.md` ranks a sample,
  for native-speaker review. That review has not been done.
- `guideline_extraction_pipeline/out/handoff_part2/README.md` lists the known limits of the chunks.
