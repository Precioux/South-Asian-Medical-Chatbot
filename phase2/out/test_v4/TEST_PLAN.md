# Re-test of tests 4, 5, 6 (phase2 structural map)

Files under test (all in out/): map_filled_v5.jsonl, tables_v6.jsonl, page_text_v10.jsonl, figures_v1.jsonl; reference: ../data/source.pdf (474 pages).
Previous versions for comparison: map_filled_v4.jsonl, tables_v5.jsonl, page_text_v9.jsonl. Rule A/B: addressing fields (page, l/t/r/b, region_id, docling_ref, parent_id, caption_of, continues_from) unchanged.
Page boxes: the region boxes are in PDF points of the page as stored by Docling (pages 4-8 are scans stored as rotated landscape pages).

4  Characters: no private-use characters, no U+FFFD, superscripts marked (^ only where the PDF has a superscript span), all strings NFC, no stray control characters in text fields.
5  Positions: boxes of words, cells and figures agree with the PDF. Sample 200 words, 200 cells, 50 figures (fixed seeds), plus ALL words and ALL boxed cells with the cheaper check: a cell must contain the words assigned to it (word box within the cell box +-2 pt, >=70% vertically); cells must lie inside the table box; cells of one table must not overlap by more than 3 pt; regions must lie on the page.
6  Order and continuity: inside every region/cell the word order equals the printed order (compare with the word boxes: line by line, left to right; a number, sign, unit or list marker must stand where it is printed); page reading order is plausible (view every page where it differs from the Poppler order, at least all flowchart pages); continues_from / continues_to links are true continuations.

Rules: strict, report numbers, do not soften; list every remaining failure (page, id, what) and say what you did not test. Seeds as in earlier tests are fine but say which you used.
Deliverable: out/test_v4/SUMMARY.md (pass/fail table first, then every remaining error, then what was not tested). Scripts, logs, figures in out/test_v4/ (new files only; modify nothing outside out/test_v4/).
