# Third look (arbiter) for cards where the two model passes disagreed: instructions

This is still a MODEL judgement, not ground truth. First read `INSTRUCTIONS.md` in this folder: its definitions,
tools and "must NOT read" list all apply, with one addition: you MAY search the chunk file
`phase2/out/chunks_v3_256.jsonl` (e.g. `grep -n` for a phrase, or python json) to check whether text
the card lacks is in ANY other chunk (the passes could see only the immediate neighbours). Still do NOT read the
cards, review.csv, precheck.json, auto_flags, or pass1.csv / pass2.csv / disagreements.csv.

Each object in your batch file is the original card input plus `pass1` and `pass2` (verdict, severity, error_type,
confidence, note, evidence) and `reason` (why it is here). Do not just pick a side: re-check the page image yourself
at full resolution (crop tool, zoom tables), verify every claim each pass makes, then decide.

## Rules for applying the definitions (so that the final verdicts are consistent)
- Severity is the WORST error in the chunk; error_type lists every error type found (`;`-separated).
- Text that the chunk lacks counts as missing (`missing_row`, major; critical if it holds a dose/number/threshold)
  only if it is cut mid-sentence/mid-row by this chunk, OR it belongs to this chunk's span and is in NO chunk of the
  chunk file (check with the chunk file). Text that is in another chunk is not missing.
- A table title / figure title / caption that is in no chunk, or that is separated from its table into another
  chunk: `caption`, minor. A chunk placed in the wrong position in the chunk sequence, or filed under the wrong
  section heading, with its text intact: `order`, minor. A heading glued to a bullet or split in two: `heading_split`, minor.
- Content repeated inside the chunk, or a whole block (e.g. a flowchart) that is also present in a neighbouring chunk
  (other than the by-design ~40-token body-text overlap and the by-design repeated header of a split table):
  `duplicate`, major.
- Flowcharts: a lost arrow/branch/Y-N label: major (`missing_row` or `other`). A branch that now leads to a dose,
  drug or threshold box under the wrong condition (the reader would give the treatment in the wrong case), or a
  lost threshold box: critical.
- Tables: a number (dose, threshold, recommendation class/level such as I / IIb / B / C, score header) that is
  missing, changed, or in the wrong cell/column: critical. Column headers lost or shifted so that columns are
  unlabelled or mislabelled, bullet glyphs as their own columns pushing items under the wrong/blank header, merged
  cell split wrongly without moving a number: major (`missing_header` / `wrong_column` / `wrong_cell`).
- Figure descriptions (Qwen3) / transcriptions: a number or threshold that is invented or misread: critical
  (`changed_number`). A stated fact (diagnosis, label, side, view, species) that the picture contradicts or does not
  support: major (`changed_word`). Generic textbook background that does not contradict the image and adds no
  number: not an error. Use `cannot_judge` only if the claim truly cannot be confirmed or refuted from the image
  (say why).
- Figure chunks and `show_image_only` tables are judged on what is shown (caption text + picture). A wrong caption or a picture that is the wrong or an incomplete picture: `caption` / `other`, minor to major; a table picture that is cut so that numbers are lost: critical.
- A typo printed in the PDF and copied faithfully is not an error.

## Output
One JSON line per card (same format as INSTRUCTIONS.md), appended to your output file in batch order:
`{"chunk_id", "verdict", "severity", "error_type", "note", "evidence", "confidence"}`. In `evidence` say what you
checked on the page and, if relevant, which pass you confirmed or refuted and why (1-3 sentences).
