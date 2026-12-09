# Test v11: chunk tests on out/chunks_v9_256.jsonl and out/handoff_part2/

You built none of this. Run from phase2/ with /mnt/__STORAGE__/scratch/__USERNAME__/miniconda3/envs/senv/bin/python, PYTHONDONTWRITEBYTECODE=1, USE_TF=0, HF_TOKEN unset,
BGE_M3_DIR=/mnt/__STORAGE__/scratch/__USERNAME__/hf_cache/hub/models--BAAI--bge-m3/snapshots/5617a9f61b028005a4858fdac845db406aefb181.
Write only inside out/test_v11/. No git, no GPU. Never run a build script with out/ as output folder.

Files: out/chunks_v9_256.jsonl, out/id_map_v9.csv, out/guideline_errata_v4.csv, out/map_filled_v8.jsonl, out/handoff_part2/. Previous: out/chunks_v8_256.jsonl. Source: ../data/source.pdf, page renders ../pages/page_NNNN.png.
Builder: out/chunk_v9_work/make_v9.py; its list of additions: out/chunk_v9_work/titles_notes.md.

C1-C13: definitions in out/test_v7/TEST_PLAN.md; scripts in out/test_v10/scripts may be copied and re-pointed. Earlier results and known exceptions: out/test_v10/REPORT_transcribed_by_builder.md.
By design in v9: a score table chunk may repeat the band table of another table id, and note/title regions (roles title, note, repeated_table). Report numbers again and say what is new.
Also:
T1 every table chunk has a title line at its top that says what the table is. Judge each of the 173 tables on its page image: is the line the right one (nearest title above, in the same section), printed text exactly, "(continued)" right? List titles that are wrong, misleading or too vague to say what the table is.
T2 every score or classification table: its numbers and their printed meaning are in the same chunk. Find them yourself from the PDF; list any still separated, and any added line or repeated band table that is wrong or attached to the wrong table. Check typed lines letter by letter.
T3 table 9275 chunks say part 1 of 2 and 2 of 2; no search text lost (compare with v8); embed_text <= 512 tokens WITH special tokens.
T4 ids and order same as v8; id_map_v9 change lists right; nothing else changed (text of non-table chunks identical).
T5 handoff: every image path exists and opens; MANIFEST sizes and sha256; every number and claim in README.md.
T6 rebuild: make_v9.py with out/test_v11/repro/ as output folder; cmp chunks and id map.

Report: write out/test_v11/REPORT.md. If the tool refuses, do not work around it: return the complete report as your final message and say so.
