# Test plan (tests 1-14 on the map, C1-C9 on the chunks)

Files under test (all in out/): map_filled_v5.jsonl (regions), tables_v6.jsonl (tables), page_text_v10.jsonl (text regions), figures_v1.jsonl and figures_v2.jsonl (OCR text cleaned),
guideline_errata_v3.csv (extra column printed_page), tables_v5_images/ (pictures of tables), excluded.csv, excluded_protected.csv.
Reference input: ../data/source.pdf (474 pages), ../out/pipeline/stage4_chunk/sections.json.
Previous versions (for the Rule B comparison only): map_filled_v4.jsonl, tables_v5.jsonl, page_text_v9.jsonl, guideline_errata_v2.csv.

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
12 Errata: guideline_errata_v3.csv (columns page, printed_page, table_or_text, printed, conflicts_with, kept_as_printed, status): every row checked against the page image/text; duplicate_of links valid; printed text of the guideline never changed.
13 Reproducibility: the builder in out/fix_v9_work/apply10.py (run with an empty output folder as argument, never into out/; senv python from phase2/) produces byte-identical map_filled_v5, tables_v6, page_text_v10, guideline_errata_v3 and tables_v5_images. Use the scripts in out/fix_v10_work only to run them, not to change them.
14 Visual check: at least 12 pages drawn with boxes and looked at (include p191, p192, p297, p298, p329, p341, p342, p453, p454, p389, p243, p104, p150, p176, plus random pages).

Chunk tests, on out/chunks_v3_256.jsonl (1,213 chunks; built from map_filled_v5; fields: chunk_id, type text/table/figure, section, chapter, pdf_pages, printed_pages, region_ids, regions[{region_id,page,box}], words, table_id, figure_id, verified, show_image_only, image_path, parts, text, search_text, embed_text, tokens, embed_tokens). Excluded regions are those with excluded=true in the map. Token counts: BGE-M3 tokenizer (env BGE_M3_DIR = /mnt/__STORAGE__/scratch/__USERNAME__/hf_cache/hub/models--BAAI--bge-m3/snapshots/5617a9f61b028005a4858fdac845db406aefb181, senv python, USE_TF=0, unset HF_TOKEN, add_special_tokens=False).
C1 every non-excluded region of the map is in at least one chunk (region_ids); no excluded region is in any chunk. (Children of a table/picture and pictures absorbed into a table chunk are listed in region_ids; say how you counted.)
C2 every text-layer word of every non-excluded text region is in the text of at least one chunk (words of figure children are allowed to be only in search_text); every non-empty table cell (except tables with show_image_only) is in its table chunk text.
C3 no chunk over 384 tokens in text; none over 512 in embed_text. List the largest ones.
C4 no chunk crosses a section (all its regions belong to its one section; chunk section matches region fields); no chunk holds two tables or two figures.
C5 every chunk has non-empty pdf_pages, printed_pages (printed = PDF - 13), region_ids, regions with boxes, section; chunk_id unique.
C6 every part of a split table repeats the caption and the header rows (parts.of > 1); a continued table without its own header uses header_from.
C7 tables with show_image_only=true have no cell text in text (only the caption and a pointer to the image) and an existing image_path.
C8 figure chunks never show ocr_text as text (text is the caption or "Figure in section ..., page N"); search_text has no raw model tokens (<|...|>), no markup, no line breaks, no long repeated runs; check on figures_v2 vs figures_v1 that only OCR noise was removed (look at 10 examples).
C9 10 random chunks of each type (text, table, figure; seed 20261208) checked on the page image: text/table cells right, boxes in the right place, caption right. Use the boxes in regions[] to draw them.

Deliverable: out/test_v5/SUMMARY.md: first a pass/fail table (# | test | checked | failed | result) with rows 1-14 and C1-C9, then every remaining error (page, region/table id, what), then what was not tested.
Put scripts, logs, figures in out/test_v5/ (new files only; do not modify any file outside out/test_v5/).
