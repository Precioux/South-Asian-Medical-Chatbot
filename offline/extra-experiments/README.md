# Experiments that did not make it into the method

Each was run, measured, and dropped (or kept only as evidence for a choice). The main pipeline is `offline/pipeline.py`.

## Rewritten for the current code (phase-2 bank, held-out queries of `search/data.py`)

| script | question | outcome |
|---|---|---|
| `section_variants.py` | Can the section step do better: weights tuned for the answer vs for "section among 3", top-3 averaging, a reranker reading the guideline chunks, section titles? | Section-tuned weights kept (196/224 expert queries). The chunk reranker got 197/224 but made one Khmer query ~12x slower on 4 CPU threads (11.3 s vs 0.9 s, int8): dropped. Titles: zero weight for en/km, 192/224. |
| `search_variants.py` | Base model only, fine-tuned only, or split (base for sections, ft-all inside)? Is the reranker worth it? Does the fine-tune generalise (ft-odd)? | Split mode: ft-all alone loses the section of new questions (km 88 vs 96%), base alone ranks worse inside (km 92.6 vs 96.2%). Reranker +0.4 points or less, kept as it is cheap. ft-odd ≈ ft-all. |
| `gate_variants.py` | Which score best rejects out-of-scope questions? | `ft_sec + clf` kept; still the weakest part (paediatric questions rejected only 20-36%). |

## Archive (first corpus, `out/offline_v1/`; need the pre-refactor modules, git commit 5fed292)

| script | what it tested | outcome |
|---|---|---|
| `embed_eval.py`, `embed_eval2-4.py` | Embedder choice (BGE-M3, EmbeddingGemma, SEA-LION-Embed, mE5, LaBSE), answer thresholds, ambiguity margins, content signals | BGE-M3; hybrid item score with answer and chunk terms. Their held-out split leaked translations of the query (fixed in `search/data.py`). |
| `embed_crosslingual.py`, `embed_crossall.py`, `embed_combined.py` | Search a km/lo/vi query against the English bank too, not only the translated one | The gain of adding the English bank (km answer@1 71 -> 78%) was leakage; leakage-free (`crossall`) own vs own+English differ by <= 0.4 points. Own language only. |
| `embed_section.py`, `embed_hierarchical.py`, `embed_flow.py` | First section-first search and answer flow | Became the section step and the suggestion-only flow. |
| `rerank_experiments.py` | Rerank 10/20 items instead of 5, rerank sections, a reranker fine-tuned on odd sections | No gain in English (no rerank 0.929, top 5 0.932, every variant 0.932); stopped before the fine-tuned reranker (`out/offline/search/reranker.ft-odd/`) was scored. |
| `audit_cosine.py` | Which signal separates good and bad translations: chrF, embedding cosine, COMET, meaning check | Kept chrF + COMET + the meaning check in `audit.py`. |
| `ablation_context.py` | Does the previous chunk in the translation prompt cause added content? 150 random chunks: A previous chunk, B none, C B + "stop where the text stops" | Yes (km added content 9 -> 5 -> 4 of 150): C is the prompt used; the section term list stays. |
| `expand_bank.py`, `search_scale.py` | Grow the bank by ~10k items in checked batches; does search hold up on a bigger bank? | Stopped after 1 batch (+592 of 1,245 generated; most losses were duplicates of the pool). Left out of the method and of the phase-2 rebuild. |
