# Model review of chunks (accuracy sample v3): instructions for each reviewer agent

You are a careful first-pass reviewer. You decide, for each chunk in your batch file, whether what the app SHOWS for the chunk
(`text_shown`, plus the picture `image_shown` when there is one) is a faithful copy of what the PDF page shows. Your judgement is a MODEL judgement, not ground truth.

Project root: `/mnt/__STORAGE__/scratch/__USERNAME__/ml` (page images in `pages/`; the chunk images are under `phase2/out/`). Run the tools from the project root as `../miniconda3/envs/senv/bin/python phase2/out/accuracy_sample_v3/tools/crop.py ...`. Python with PIL + pymupdf: `../miniconda3/envs/senv/bin/python`
(run from the project root). Put temporary crops ONLY in your scratch folder (given in your prompt).

## What you may read
- your batch file `phase2/out/accuracy_sample_v3/batches/<passN>_batch_XX.json` (one object per card: chunk_id,
  stratum, type, section, pdf_pages, printed_pages (= PDF page - 13), locate_hint_crop_boxes_pt (where the
  chunk is on the page, PDF points, top-left origin), text_shown, image_shown (path of the picture the app shows with the chunk, relative to phase2/; null = none), show_image_only, part (split-table part info), and the
  previous_chunk / next_chunk (first 600 characters) in the chunk file, so you can tell whether content the chunk lacks is in a neighbour);
- this file;
- page images `pages/page_NNNN.png` (200 DPI) - ALWAYS through the crop tool at full resolution:
  `../miniconda3/envs/senv/bin/python phase2/out/accuracy_sample_v3/tools/crop.py PAGE OUT.png --box x0 y0 x1 y1 --zoom 1.5`
  (or `--top 0 --bottom 0.5` for page fractions). A whole page is 1700x2200 px and will be shrunk when you view it:
  view it in halves or thirds, and zoom (1.5-2) into tables and small print. Read every cell.
- the PDF text layer of a page, as an aid to locate text and to double-check spelling of numbers:
  `../miniconda3/envs/senv/bin/python phase2/out/accuracy_sample_v3/tools/textlayer.py PAGE`. The page IMAGE is
  the authority, especially for which cell / column / row a value is in (the text layer has no cells).

## What you must NOT read (it would bias you or break independence)
Anything else under `phase2/` or `out/` beyond: your batch file, this file, the tools, the page images, and the picture files named in `image_shown`. In particular no `cards/`, `review.csv`, `sample.json`, other batch files, `pass1/` or `pass2/` files other than the one output file you write, no chunk file, no map / tables / figures jsonl, no work log, no `out/accuracy_sample/` (the old sample), no test folders. Do not run the project's scripts. Do not modify any file.

## Definitions (use exactly these)

**verdict**
- **right**: every number, unit, word and table cell is where the page puts it, and nothing is duplicated or missing.
- **wrong**: anything else. A wrong row also needs a severity and at least one error_type.
- **cannot_judge**: only if you truly cannot check: the page region is unreadable, or the chunk makes claims that
  the page image cannot confirm or refute (e.g. Khmer text you cannot read reliably, a clinical interpretation of an
  ECG trace). Say exactly why. Do NOT guess. A scanned page or a picture is still checkable if you can read it.

**severity** (only when wrong; the worst error in the chunk)
- **critical**: a dose, number, unit or threshold is changed, missing, or in the wrong cell or column.
- **major**: structure is wrong (columns, merged cells, missing header, continued table not linked, lost row) or text
  is duplicated or missing, but no dose or number is in a wrong place.
- **minor**: order, caption or heading problems that do not change the meaning.

**error_type** (one or more, separated by `;`): `wrong_cell`, `wrong_column`, `changed_word`, `changed_number`,
`missing_row`, `missing_header`, `not_linked_continuation`, `duplicate`, `order`, `caption`, `heading_split`, `other`
(explain in note).

## How to judge (scope and by-design behaviour)
- You judge what the app SHOWS: `text_shown` and, if present, `image_shown`. Nothing else is stored for display. (The chunks also carry a hidden search text; you do not see it and it is not judged.) A chunk that shows the picture instead of reading numbers from it is judged on what is shown: for a figure chunk or a `show_image_only` table the text is only a caption; judge (a) whether the caption is the right one for that picture, (b) whether the picture shown is the right and complete picture for the chunk (the table / figure at `locate_hint_crop_boxes_pt`, nothing cut off), (c) whether the caption text is spelled/numbered as printed. A generic caption "Figure in section N (title), page P" is by design for a picture without a printed title: not an error if the page number and section are right.
- Judge only this chunk against the part of the page it covers. Content of the page that belongs to a neighbouring chunk (see previous_chunk / next_chunk) is not "missing" - unless this chunk cuts it in the middle (half a sentence, a table row split) or the content is in NO chunk nearby that you can see.
- By design, NOT errors: a text chunk can start with the last 1-3 sentences of the previous chunk (overlap, about 15%); a later part of a split table repeats the caption and the header rows (`part`: part k of n); markdown markup (`**`, `|`, `<br>`) and bullet glyph differences; hyphenation/line-break joins; a typo that is in the PDF itself copied faithfully (note it, verdict unaffected); text of several consecutive regions joined with line breaks.
- Table cells are written as a markdown table; row spans repeat the text in each row and column spans show the text once (approximation: not an error). Compare every cell with the page image, row by row. A part of a split table covers only some rows: only those rows are judged.
- A table continued from the previous page whose part on this page has no header: `missing_header` / `not_linked_continuation` as in the definitions, unless `part.header_from` says the header of the first part is used (then the header is repeated in the text).
- Check every number and unit. Compare table cells cell by cell, row by row, with the image.

## Output
Write ONE JSON object per card, one per line, to the output file given in your prompt (JSONL), in batch order:
`{"chunk_id": ..., "verdict": "right|wrong|cannot_judge", "severity": "critical|major|minor|" , "error_type": "a;b|",
  "note": "what is wrong and where (row/col, value on page vs in chunk); empty if right",
  "evidence": "1-2 sentences: the exact cell/line on the page vs the chunk that decides the verdict (also for right: what you checked)",
  "confidence": "high|medium|low"}`
severity and error_type are empty strings unless verdict is wrong. Write the file incrementally (append after each
card) so nothing is lost. When done, reply with a short summary: counts of right/wrong/cannot_judge and any card you
found hard.
