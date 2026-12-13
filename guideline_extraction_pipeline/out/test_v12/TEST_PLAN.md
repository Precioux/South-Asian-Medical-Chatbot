# Test v12: ONLY what changed since the tested copy

You built none of this. Run from phase2/ with /mnt/__STORAGE__/scratch/__USERNAME__/miniconda3/envs/senv/bin/python, PYTHONDONTWRITEBYTECODE=1, USE_TF=0, HF_TOKEN unset,
BGE_M3_DIR=/mnt/__STORAGE__/scratch/__USERNAME__/hf_cache/hub/models--BAAI--bge-m3/snapshots/5617a9f61b028005a4858fdac845db406aefb181.
Write only inside out/test_v12/. No git, no GPU. Never run a build script with out/ as output folder.

Under test: out/chunks_v10_256.jsonl, out/id_map_v10.csv, out/guideline_errata_v5.csv, out/handoff_part2/ (README.md; its "<!-- STATUS -->" line is a placeholder filled after this test, ignore it).
Tested copy before: out/test_v11/chunks_v9_as_tested.jsonl; its report: out/test_v11/REPORT.md. Intermediate: out/chunks_v9_256.jsonl. Source: ../data/source.pdf, page renders ../pages/page_NNNN.png (200 dpi). Map: out/map_filled_v8.jsonl.

SCOPE: only the chunks listed in out/test_v12/changed.tsv (verify yourself that this list is complete: diff the files), errata row E39, and README statements. Do not re-run the full chunk tests.
For every listed chunk, looking at the page images:
A. Title right and specific: it says what the table is, is the right printed title (nearest above, same section), "(continued)" right.
B. Meanings next to their tables: added notes, band tables, footnotes, FDA definitions, mWHO lists are attached to the right table, nothing wrong or missing for that table; check the findings of test v11 (T1, T2) are really fixed.
C. Text as printed: every added or typed line letter by letter against the page. FDA short form: every excerpt verbatim, and does any omission ("…") change the meaning? mWHO lists complete, in order, under the right class.
D. Nothing else changed: ids and order; no earlier content lost; embed_text <= 512 BGE-M3 tokens with special tokens; pdf_pages / printed_pages / regions sensible; errata_ids and E39 text right.
E. README: every statement and number true (files, counts, token numbers, flags, chunk ids, known limits).

Do not write a report file: return the complete report as your final message (pass/fail table, every error with page and chunk id, what you did not check).
