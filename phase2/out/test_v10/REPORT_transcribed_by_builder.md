# Test v10 (chunks v8): transcription by the BUILDER of the independent sub-agent's report. The tester could not write REPORT.md (tool refused; it did not work around it). Model-judged, no clinical review.
Tested file: chunks_v8_as_tested.jsonl (the first v8). The delivered chunks_v8 was rebuilt afterwards and NOT re-tested by an agent.

PASS: C1, C3, C4, C5, C7, C8 (remark), C9, C10, C11, C12, C13, S2 (no words lost; flag bug), S4 (remark), S6 (byte-identical).
FAIL: C2 (inherited bullet glyphs: 3444 5365 5375 5885 6025 6029 6451 6453 6461); C6 (3157 and s46_..._0043 inherited; new: table 9275 in two chunks, both "part 1 of 1");
S1 (typed lines all match the pages; but score tables without title in their own chunk: p287, p252 qSOFA, p324, p325, p295, p405; notes in a neighbouring chunk: p43, 44, 80, 81, 261, 296, 304, 327, 386, 393); S3 (E37 wrong fragment order); S5 (3 wrong README claims; images and MANIFEST right).

## Errors and what the builder did afterwards (checked by the builder only)
| error | after the test |
|---|---|
| 9 added chunks carried two search_split flags | fixed |
| E37 and s46_..._0007: damaged line's fragments out of printed order | fixed |
| s15_..._0016, s25_..._0017: 513 tokens with special tokens | split limit lowered; max 512 with special tokens |
| table 9275 cell cut across two chunks | split between cells only |
| new id reused an id of an old chunk file (s34_..._0016) | new ids start above all earlier ids (now _0017) |
| errata v4 line endings differed from v3 | CRLF |
| README claims (p419 "as printed", p34 titles, split flags); limits missing | reworded; limits added |
| score tables without own title or notes in neighbouring chunks | NOT fixed (listed in README) |
| 9275 split chunks both part 1 of 1 | not changed (by design of the split) |

Not tested: clinical correctness; map tests 1-14; p4-8; table cells beyond the pages viewed; score content inside figures line by line; whether the OCR model's own output was truncated; uncapped.py not re-run.
