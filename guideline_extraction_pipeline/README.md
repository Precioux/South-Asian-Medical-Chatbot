# Guideline Extraction Pipeline

This folder turns the Cambodian Ministry of Health clinical practice guideline (474-page PDF) into **1,215 search chunks**, each linked to its page and box in the PDF. The final output is `out/handoff_part2/`: chunks v10, 173 images and the list of 39 errors found in the printed guideline. Part 2 (offline mode) reads only that folder.

`archive/WORKLOG.md` is the full work log, step by step and newest first: why each decision was made, every test and its result, and the known limits. This README says how to reproduce the result.

## Start here

- **The result:** `out/handoff_part2/`. It holds `chunks_v10_256.jsonl` (1,215 chunks), the figure and table images, `guideline_errata.csv` and its own `README.md` with every field. This is the only folder Part 2 needs.
- **The code, steps 1-7** (layout and text): the `.py` files in this folder, run in the order of section 3.
- **The code, later steps** (tables, figures, chunks): `out/<step>_work/`. Each step keeps its script next to its saved decisions and reports, because every script reads and writes fixed paths under `out/`.
- **Every intermediate version** (`out/page_text_v*`, `tables_v*`, `map_filled_v*`, `chunks_v*`, ...) stays in `out/`, because each step reads the version before it. The final versions are `chunks_v10_256.jsonl`, `map_filled_v8.jsonl`, `tables_v8.jsonl` and `figures_v4.jsonl`.
- **Evidence for the report:** `out/tables_3a3/scores.md` (table tools), `out/accuracy_sample_v3/` (error rate), `out/test_v5/` and `out/test_v12/` (tests).
- **Everything else** that no script reads is in `archive/out/`.

The layout follows the code: the scripts use fixed relative paths, so files were left where the code expects them rather than moved into a tidier tree.

## Folder map

| Where | What |
|---|---|
| `*.py` in this folder | Steps 1-7 of the text map (`run_docling.py` ... `fix_v5.py`, `xycut.py`); `draw_map.py`, `draw_map2.py` draw the visual checks of steps 2-3 |
| `out/*.jsonl`, `out/*.csv` | Every version of every output (`page_text_v1`...`v10`, `tables_v1`...`v8`, `map_filled_v1`...`v8`, `figures_v1`...`v4`, `chunks_v2`...`v10`, errata v1-v5). Older versions stay: each step reads the one before it. |
| `out/<step>_work/` | The scripts of one step, its saved decisions and its reports (table below) |
| `out/tables_3a/`, `tables_3a2/`, `tables_3a3/`, `tables_3b/` | Table tool comparison (Table 1 of the report) and the shared table helpers |
| `out/accuracy_sample_v3/` | The 100-chunk error-rate sample |
| `out/test_v1/`, `test_v5/`, `test_v11/`, `test_v12/` | Tests kept next to the pipeline: `test_v5` and `test_v12` are cited in the report; `test_v1` holds helper libraries and `test_v11` holds the chunks `test_v12` compares with |
| `out/handoff_part2/` | **Final output** for Part 2 |
| `out/handoff_part2_v9/` | Previous handoff, kept in place only because `test_v12` reads it. Do not use it. |
| `archive/out/` | Superseded copies and older tests, kept for the record (see "Archive" below) |

## Archive

`archive/WORKLOG.md` is the work log (see the top of this README). `archive/out/` holds what no remaining script reads: the earlier handoff folders `handoff_part2_v6`-`v8`, the first release `release_v1` and its builder `release_work`, the tests `test_v2`-`v4` and `test_v6`-`v10`, and `figures_comparators_to_check.csv`. They were moved, not changed or deleted. The scripts inside still use their original paths (`out/test_v7/...`): to re-run one, move its folder back to `out/` first.

## 1. What you need

| Item | Where | Notes |
|---|---|---|
| Source PDF | `../data/source.pdf` | **Not in the repository** (see the root README, "Data that is not in the repo"). 474 pages, about 31 MB, text layer on 469 pages. Every step that reads the PDF needs it. |
| Python environment `senv` | conda | Python 3.10.18, PyMuPDF 1.28.2, Pillow 12.1.0, transformers 4.50.0, torch 2.8.0. Pin PyMuPDF: word boxes and glyph decoding depend on its version. |
| BGE-M3 tokenizer | `BGE_M3_DIR` environment variable | Folder of the `BAAI/bge-m3` snapshot that holds `tokenizer.json` (snapshot `5617a9f6…`). Only the chunk steps need it, to count tokens. |
| Docling 2.156.0 | GPU job | Only to re-create `out/docling_raw.json`, which is already committed. |
| MinerU 2.5 | GPU job | Model `opendatalab/MinerU2.5-2509-1.2B` through `mineru-vl-utils` 2.0.10 (transformers 4.57.6, torch 2.6.0+cu124). Only to re-create the committed raw outputs. |
| Tesseract 5.5.4 | conda env `ocrenv` | English, `--psm 6`, 200 dpi. Only to re-create the committed word boxes. |
| Poppler (`pdftotext`), pypdfium2 | test environment | Only for the tests in `out/test_v*/`. |

Every script runs **from this folder** (`guideline_extraction_pipeline/`) with the `senv` Python: `python <script> [outdir]`.

Job scripts and a few paths contain placeholders for the cluster: `__STORAGE__`, `__USERNAME__`, `__UID__`, `__GID__`, `__IMAGE__`. Replace them with your own values before you submit a job. This folder was called `phase2/` while the pipeline was built: the job scripts, the docstrings and `archive/WORKLOG.md` still use that name, so read `phase2/` there as this folder.

## 2. GPU, OCR and Claude outputs are committed

You do not need a GPU, an OCR engine or Claude to rebuild the chunks. Their outputs are saved in the repository, and the CPU steps read them:

| Output | Made by | Saved in |
|---|---|---|
| Docling layout | `run_docling.py`, job `jobs/run_docling_phase2.sh` (A100, 113 s, OCR off) | `out/docling_raw.json` |
| MinerU drafts of image tables | `out/tables_v1_work/jobs/`, `out/tables_v2_work/jobs/` | `out/tables_v*_work/mineru_raw/` |
| MinerU OCR of the 205 pictures (search text only) | `out/figures_v1_work/jobs/run_ocr.py` | `out/figures_v1_work/ocr/` |
| Tesseract word boxes (cell boxes of image tables, p165 panels) | `out/fix_v12_work/run_ocr.sh`, `out/chunk_v7_work/panels.py` | `out/fix_v12_work/ocr*/`, `out/chunk_v7_work/ocr_p165/` |
| Claude decisions: table grids as boundaries and merges (no typed text), blind re-builds | Claude Code sub-agents (instructions in `REVIEW.md`, `BLIND.md`, `CHECK.md`) | `out/fix_v8_work/spec/`, `out/fix_v9_work/spec/`, `compare.json` |
| Claude decisions: cells of image-only tables, typed from the page image and checked by a second agent | sub-agents (`IMG_BUILD.md`, `IMG_CHECK.md`) | `out/tables_v1_work/img/`, `out/tables_v2_work/img/`, `imgcheck/` |
| Claude decisions: picture classes, figure and table titles chosen on the page images | written into the scripts | `out/tables_v2_work/classify.py`, `out/figures_v1_work/titles.py`, `out/chunk_v6_work/apply13.py`, `make_v8.py`, `make_v9.py` |
| Reference tables used to compare table tools | sub-agents, checked by other agents | `out/tables_3a/ref_specs/`, `ref_check/` |

## 3. Build order

Each step reads the previous version and writes a new one; no file is changed in place. File names carry the version (`map_filled_v8`, `chunks_v10`, ...).

| Step | Script(s) | Reads | Writes |
|---|---|---|---|
| 1 Layout | `run_docling.py` (GPU), `build_map.py` | PDF | `docling_raw.json`, `page_map.jsonl` |
| 2-3 Map fixes | `fix_map.py`, `fix_map2.py` | `docling_raw.json`, PDF | `page_map_v2`, `page_map_v3` (9,377 regions) |
| 4 Text | `fill_text.py`, `fix_v1.py` | `page_map_v3`, PDF | `page_text_v1`, `v2` |
| 5-7 Text fixes | `fix_text.py`, `fix_v4.py`, `fix_v5.py` | previous `page_text`, PDF | `page_text_v3` to `v5` |
| 3a Table tool comparison | `out/tables_3a/run_tools.py`, `score.py`; `out/tables_3a3/score3.py` | references, tool outputs | `scores.md` (Table 1 of the report) |
| 3b Tables | `out/tables_v1_work/build_text.py`, `finalize.py` | `page_text_v5`, `docling_raw.json`, `img/` | `tables_v1` |
| 3c Tables in pictures | `out/tables_v2_work/classify.py`, `finalize_v2.py` | `tables_v1`, `img/` | `tables_v2`; `guideline_errata.csv` was written by hand in this step |
| 4 Figures | `out/figures_v1_work/crops.py`, `build.py` | `page_text_v5`, `ocr/`, PDF | `figures_v1`, `page_text_v6`, WebP images |
| 5 Filled map | `out/map_filled_work/build.py` | `page_text_v6`, `tables_v2`, `figures_v1` | `map_filled_v1` |
| 5b Underlined signs | `out/fix_v7_work/detect.py`, `apply.py` | v6 / v2 / v1 | `page_text_v7`, `tables_v3`, `map_filled_v2` |
| 5c Table review | `out/fix_v8_work/build.py`, `apply.py` | `spec/` | `page_text_v8`, `tables_v4`, `map_filled_v3` |
| 6b Last tables, misaligned print | `out/fix_v9_work/build.py`, `apply9.py` | `spec/`, `compare.json` | `page_text_v9`, `tables_v5`, `map_filled_v4`, errata v2 |
| 7 Small fixes | `out/fix_v10_work/apply10.py` | v9 / v5 / v4 | `page_text_v10`, `tables_v6`, `map_filled_v5`, errata v3 |
| 7 Chunks | `out/chunk_v2_work/chunk_v2.py` | `map_filled_v5` | `chunks_v2_256` |
| 8 Figure search text | `out/chunk_v3_work/make_v3.py` | `figures_v1`, `chunks_v2` | `figures_v2`, `chunks_v3` |
| 9 | `out/fix_v11_work/apply11.py`, `out/chunk_v4_work/chunk_v4.py` | v5 / v6 / `figures_v2` | `map_filled_v6`, `tables_v7`, `chunks_v4` |
| 10 | `out/fix_v12_work/apply12.py`, `out/chunk_v5_work/chunk_v5.py` | `ocr*/`, v6 / v7 | `map_filled_v7`, `tables_v8`, `figures_v3`, `chunks_v5` |
| 12 | `out/chunk_v6_work/apply13.py`, `chunk_v6.py` | v7 | `map_filled_v8`, `figures_v4`, `chunks_v6` |
| 13 | `out/chunk_v7_work/panels.py`, `make_v7.py` | `chunks_v6` | `figures_v5`, `chunks_v7` |
| 14 | `out/chunk_v8_work/uncapped.py`, `make_v8.py` | `chunks_v7` | `chunks_v8`, errata v4 |
| 15 | `out/chunk_v9_work/make_v9.py` | `chunks_v8` | `chunks_v9` |
| 16 | `out/chunk_v10_work/make_v10.py` | `chunks_v9`, `map_filled_v8` | **`chunks_v10_256`**, errata v5 |
| Handoff | `out/chunk_v10_work/build_handoff.py` | `chunks_v10`, errata v5, images | **`out/handoff_part2/`** |

Chunk settings: BGE-M3 tokens without special tokens, target 256, maximum 384, `embed_text` at most 512. The chunking rules are in `archive/WORKLOG.md`, Step 7.

## 4. Rebuild and check

The builders never overwrite a committed file. To check a step, write its output somewhere else and compare it with the committed file:

```bash
cd guideline_extraction_pipeline
mkdir -p /tmp/rebuild
python out/fix_v11_work/apply11.py /tmp/rebuild
cmp /tmp/rebuild/map_filled_v6.jsonl out/map_filled_v6.jsonl
cmp /tmp/rebuild/tables_v7.jsonl     out/tables_v7.jsonl
```

- Scripts that take `[outdir]` (most of them from step 5c on) write there.
- The early scripts and `build_handoff.py` write to fixed paths in `out/` and stop if the file exists. Run them in a copy of this folder after moving the target file out of the way, then compare.
- The chunk scripts also need `BGE_M3_DIR`.

Checked on 2026-12-13 on a fresh clone without the PDF:
- `apply11.py` rebuilt `map_filled_v6`, `tables_v7` and `excluded_v2` byte-identically.
- `build_handoff.py` rebuilt `out/handoff_part2/` byte-identically (177 files).

Steps that open the PDF stop with `no such file: '../data/source.pdf'` until the PDF is in place.

## 5. Tests and accuracy sample

- `out/test_v*/`: independent tests, one folder per version, each with `TEST_PLAN.md`, `SUMMARY.md` or `REPORT.md`, and `scripts/`. `test_v5/` holds the completeness checks: every one of the 116,684 words once, and all 2,105 number-unit pairs, read with Poppler and pdfium. `test_v12/` is the last test.
- `out/accuracy_sample_v3/`: the 100-chunk error-rate sample.
  - `build_sample_v3.py` draws it (seed 20261208).
  - `inputs/INSTRUCTIONS.md` gives the reviewers' rules.
  - `pass1/` and `pass2/` hold the two blind Claude passes, and `third_look/` the disagreements.
  - `score.py` writes `score_output.txt`.
  - The sample was judged on `chunks_v3`, not on the final `chunks_v10`.

## 6. Limits

- No clinician has reviewed the content. All error rates are model judgements of faithfulness to the printed page.
- `out/handoff_part2/README.md` lists the known limits of the chunks for anyone who uses them.
