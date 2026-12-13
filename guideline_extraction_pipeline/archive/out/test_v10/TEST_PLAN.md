# Test v10: chunk tests on out/chunks_v8_256.jsonl and out/handoff_part2/

You built none of this. Run from phase2/ with /mnt/__STORAGE__/scratch/__USERNAME__/miniconda3/envs/senv/bin/python, PYTHONDONTWRITEBYTECODE=1, USE_TF=0, HF_TOKEN unset,
BGE_M3_DIR=/mnt/__STORAGE__/scratch/__USERNAME__/hf_cache/hub/models--BAAI--bge-m3/snapshots/5617a9f61b028005a4858fdac845db406aefb181 (add_special_tokens=False).
Write only inside out/test_v10/. No git, no GPU. Never run a build script with out/ as output folder.

Files: out/chunks_v8_256.jsonl, out/id_map_v8.csv, out/guideline_errata_v4.csv, out/map_filled_v8.jsonl, out/handoff_part2/. Previous: out/chunks_v7_256.jsonl. Source: ../data/source.pdf, page renders ../pages/page_NNNN.png.
Builder: out/chunk_v8_work/ (uncapped.py, make_v8.py).

C1-C13: definitions in out/test_v7/TEST_PLAN.md; scripts in out/test_v9/scripts may be copied and re-pointed. Known exceptions and by-design points: out/test_v9/SUMMARY.md. Intended in v8: two arrow-only chunks removed
(their regions 8583, 8585 are then in no chunk); several chunks may share one figure or table (split_of). Report numbers again and say what is new.
Also:
S1 No score table misses its printed title or footnote. Find the score/scale/grading/risk tables and score figures yourself from the PDF (NEWS-2, VSDT, SOFA, qSOFA, GCS, CURB-65, Killip, TIMI, HEART, GRACE, Wells, Geneva, Padua, Caprini, IMPROVE, NYHA, mWHO and any other), look at each page image,
   and check that every printed title, footnote, note, abbreviation line and source line is in a chunk's shown text (or visibly inside a shown image). Say where it is in a different chunk from the table. Check each line typed into make_v8.py letter by letter against the page image.
S2 Nothing of any figure search_text / OCR is cut: for each split group compare the joined search_text with the full source (map ocr_text / text_inside, and out/chunk_v7_work/ocr_p165/); look for other silent truncation.
S3 errata v4: the two new rows are right on p419 and the p409 counterparts they name are right; ids on the right chunks; all older ids still point to the same rows.
S4 removed ids recorded in id_map_v8; all other old ids kept; new ids unique; only the listed chunks changed.
S5 README wording: check every number and claim in out/handoff_part2/README.md against the files; flag anything wrong, understated or unclear. Every image_path exists and opens; MANIFEST sizes and sha256.
S6 rebuild: run uncapped.py only if it writes inside the allowed folder (it writes out/chunk_v8_work/uncapped.json: do not run it); run make_v8.py with out/test_v10/repro/ as output and cmp the three files.

Deliverable: write your own report to out/test_v10/REPORT.md (pass/fail table C1-C13 and S1-S6; every error with page and chunk id; what was not tested). The user asked for the tester to write this file itself.
If the tool refuses to let you write it, do not work around the refusal: return the complete report as your final message and say that it was refused.
