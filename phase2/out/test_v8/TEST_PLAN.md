# Test v8: chunk tests C1-C16 on out/chunks_v6_256.jsonl

You built none of this. Run from phase2/ with /mnt/__STORAGE__/scratch/__USERNAME__/miniconda3/envs/senv/bin/python, PYTHONDONTWRITEBYTECODE=1, USE_TF=0, HF_TOKEN unset,
BGE_M3_DIR=/mnt/__STORAGE__/scratch/__USERNAME__/hf_cache/hub/models--BAAI--bge-m3/snapshots/5617a9f61b028005a4858fdac845db406aefb181 (tokens: add_special_tokens=False).
Write only inside out/test_v8/. No git, no GPU. Never run a build script with out/ as its output folder.

Files under test: out/chunks_v6_256.jsonl (1,208 chunks), out/map_filled_v8.jsonl, out/figures_v4.jsonl, out/id_map_v6.csv. Tables (cells with row_span/col_span) are in the map (and out/tables_v8.jsonl).
Previous: out/chunks_v5_256.jsonl, out/map_filled_v7.jsonl, out/figures_v3.jsonl. Source: ../data/source.pdf. Builders: out/chunk_v6_work/apply13.py, chunk_v6.py.

C1-C13: the definitions are in out/test_v7/TEST_PLAN.md (section "Chunk tests" and "Extra tests"); scripts in out/test_v7/retest2/scripts and out/test_v7/scripts may be COPIED into out/test_v8/ and re-pointed
(v5 -> v6, id_map_v5 -> id_map_v6, map v7 -> v8). Known, accepted exceptions from test v7 are in out/test_v7/SUMMARY.md: report them again, and say if anything is new.

Changes in v6 that you must check, not assume:
- Merged cells: in a table chunk's `text`, a cell spanning several rows/columns shows its text in EVERY position it covers, with a note "(merged: ...)" once per chunk.
- Continued tables (table has header_from): every part has the first part's caption as "<caption> (continued)". Known: p116 (table 2305) part of Table 4. Lists: out/chunk_v6_work/item2_continued.md.
- Figure titles: 23 figures take a title printed next to them (possibly bottom of the previous page): out/chunk_v6_work/item3_figure_titles.md. Known: p220.
- Figure image_path is now WebP (figures_v3/webp/...), relative to out/.
- Design choice: split points are those of v5, so the shown `text` of table chunks can now exceed 384 tokens; `embed_text` is the compact form (merged text once) and must stay <= 512.
  For C3 report both facts with numbers (how many over, the largest); do not hide it.
- Chunk ids must all be kept, same order; text chunks must be identical to v5.

New tests:
C14 no table chunk has an empty markdown cell at a position covered by a merged cell with text. Write your OWN grid reconstruction from the map cells and your own markdown parser (do not import or copy chunk_v6.py);
    check header rows and body rows, including headers taken from header_from; also check that the text in each covered position equals the cell text, and that every merged cell shown carries the note at least once in that chunk.
    Also look for the opposite error: text put into a position that no cell covers, or a value moved to another column/row (compare every markdown row with your grid).
C15 continued captions: every chunk of every table with header_from; list those without and why (is a title printed on the page of the first part?).
C16 figure titles: check at least 10 of the 23 on the page image (include p220 and p212): is it really printed next to that figure, is it the title of THAT figure, exact wording; also look at 10 figures that still have a generic caption and say whether a real title was missed.
Also: view p115 and p116 and compare the antidote table chunks cell by cell (Pyridoxine, Sodium bicarbonate).
Reproducibility: copy the inputs into a folder under out/test_v8/repro/ and run apply13.py and chunk_v6.py with that folder as output; cmp with out/.

Deliverable: out/test_v8/SUMMARY.md: pass/fail table (# | test | checked | failed | result) C1-C16, then every error (page, table/figure/chunk id, what), then what was not tested.
If you cannot write that file, return the complete report as your final message.
