# Test plan (tests 1-14) for the phase2 structural map

Files under test (all in out/): map_filled_v4.jsonl (regions), tables_v5.jsonl (tables), page_text_v9.jsonl (text regions), figures_v1.jsonl,
guideline_errata_v2.csv, tables_v5_images/ (pictures of tables), excluded.csv, excluded_protected.csv.
Reference input: ../data/source.pdf (474 pages), ../out/pipeline/stage4_chunk/sections.json.
Previous versions (for the Rule B comparison only): map_filled_v3.jsonl, tables_v4.jsonl, page_text_v8.jsonl.

Rules every file must obey (Rule A / Rule B): every region keeps page, l/t/r/b, region_id, docling_ref, parent_id, caption_of, continues_from; every link target is a valid region_id;
counts of non-null parent_id / caption_of / continues_from / docling_ref are checked against the previous version.

Tests (a pass/fail with numbers for each; sample with a fixed seed where sampling is used):
1  File and schema: every line parses; required fields and types; unique region_id; links valid; no input field lost relative to the previous version; new fields are consistent.
2  Completeness: for each page compare all words/characters/numbers of the PDF text layer (use two engines, e.g. PyMuPDF and pdfium/Poppler) with the text in the files; nothing missing, nothing duplicated; words outside cells listed.
3  Numbers with units and signs: every number next to a unit or sign (<, >, >=, <=, %, mg, mcg, mL ...) in the PDF stays next to it in the files; underlined ">=" signs (a ">" glyph with an underline in the PDF drawing layer) are stored as >=.
4  Characters: no private-use characters, no U+FFFD, superscripts marked, NFC, no stray control characters.
5  Positions: boxes of words, cells and figures agree with the PDF (sample of 200 words, 200 cells, 50 figures, plus all of them with a cheaper check).
6  Order and continuity: within each region/cell the word order equals the printed order (compare with the word boxes: a number, sign or unit must stand where it is printed, not at the start/end of the line); page reading order is plausible (view every page where it differs from the engine order); continues_from / continues_to links are true continuations.
7  Tables: structure and cell content against the page image: all tables with verified != "reference" that were not reviewed; a random 15 of the reviewed ones; header_rows, spans, row/column pairing, words in no cell; tables flagged show_image_only must carry table_image (file exists) and must not be offered as text; check whether other tables show the same misalignment in the printed page (print itself misaligned).
8  Figures: captions, classes, image files exist, 20 random by eye.
9  References and links: "Table N" / "Figure N" mentions resolve to the right region; no bad links.
10 Sections: 51 sections, printed page = PDF page - 13, section starts viewed on 13 pages.
11 Excluded: no table or clinical number is excluded; hidden text not counted as content.
12 Errata: guideline_errata_v2.csv (columns page, table_or_text, printed, conflicts_with, kept_as_printed, status): every row checked against the page image/text; duplicate_of links valid; printed text of the guideline never changed.
13 Reproducibility: the builder in out/fix_v9_work/apply9.py (run with an empty output folder as argument, never into out/) produces byte-identical files.
14 Visual check: at least 12 pages drawn with boxes and looked at (include p191, p192, p297, p298, p329, p341, p342, p453, p454, p389, p243, p104, p150, p176, plus random pages).

Deliverable: out/test_v3/SUMMARY.md: first a pass/fail table (# | test | checked | failed | result), then every remaining error (page, region/table id, what), then what was not tested.
Put scripts, logs, figures in out/test_v3/ (new files only; do not modify any file outside out/test_v3/).
