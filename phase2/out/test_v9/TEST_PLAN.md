# Test v9: chunk tests on out/chunks_v7_256.jsonl and out/handoff_part2/

You built none of this. Run from phase2/ with /mnt/__STORAGE__/scratch/__USERNAME__/miniconda3/envs/senv/bin/python, PYTHONDONTWRITEBYTECODE=1, USE_TF=0, HF_TOKEN unset,
BGE_M3_DIR=/mnt/__STORAGE__/scratch/__USERNAME__/hf_cache/hub/models--BAAI--bge-m3/snapshots/5617a9f61b028005a4858fdac845db406aefb181 (add_special_tokens=False).
Write only inside out/test_v9/. No git, no GPU. Never run a build script with out/ as output folder.

Files: out/chunks_v7_256.jsonl (1,208), out/map_filled_v8.jsonl, out/id_map_v7.csv, out/handoff_part2/. Previous: out/chunks_v6_256.jsonl. Source: ../data/source.pdf, page renders ../pages/page_NNNN.png.
Builder of v7: out/chunk_v7_work/panels.py, make_v7.py.

C1-C13: definitions in out/test_v7/TEST_PLAN.md ("Chunk tests" and "Extra tests"); scripts in out/test_v8/scripts may be COPIED and re-pointed (v6->v7, id_map_v6->id_map_v7). Accepted exceptions and by-design points
(shown text of table chunks may exceed 384 tokens; embed_text <= 512) are in out/test_v8/SUMMARY.md: report numbers again and say what is new.
Also:
N1 no chunk is empty: every chunk has non-blank text; list every chunk that gives a reader nothing (only a generic caption AND no image, label-only, footnote-only, decorative).
N2 no printed panel is missing: look for yourself (your own method, do not reuse out/chunk_v7_work/ink.py) for printed panels, boxes, tables, figures or text blocks that no chunk holds (as text or as an image). Page images matter, not only the map.
   Then compare with the builder's list out/chunk_v7_work/item1_missing_content.md and say what is wrong or missing in it.
N3 p165: compare s14_cardiopulmonary_arrest_basic_0033/_0034 with the page: headings exact, image complete, search_text (OCR) errors that matter (numbers, units, drug names, negations).
N4 p410/411 and p420/421: judge on the page images whether Class I / Level B is right for the first block of p411 and p421 (the letters are printed on the previous page). Say how sure you are and why.
N5 p167: "Pediatric defibrillation" gone from the figure chunk and present before its paragraph; nothing else lost.
N6 all ids kept in the same order; only the chunks listed in id_map_v7 changed; handoff: every image_path exists, images open, MANIFEST hashes right, README claims match the files (check each number and claim).
N7 rebuild: copy nothing into out/; run make_v7.py with a folder under out/test_v9/repro/ as output and cmp with out/chunks_v7_256.jsonl.

Deliverable: out/test_v9/SUMMARY.md (pass/fail table C1-C13, N1-N7; then every error with page/chunk id; then what was not tested). If you cannot write it, return the complete report as your final message.
