import csv,collections,hashlib,json
T='out/test_v1'
rd=lambda f:list(csv.DictReader(open(f'{T}/{f}')))
def wr(name,head,rows):
    with open(f'{T}/{name}','w',newline='') as f:
        w=csv.writer(f); w.writerow(head); w.writerows(rows)
# findings made by eye
tables=[
 (296,6032,'sample','critical','GRACE risk table scrambled: sign and number in different cells'),
 (435,8630,'sample','critical','Indomethacin dose written as false superscripts "^25 ^to ^50 ^mg ^orally"; last colchicine row split'),
 (406,8144,'sample','critical','merged Orthopedics cell split; changes which rows LMWH/Rivaroxaban belong to'),
 (269,5392,'sample','structure','bullets split into own column; category-row spans lost'),
 (273,5501,'sample','structure','4 columns, print has 3'),
 (49,1070,'sample','header','header_rows 0, a header is printed'),
 (290,5908,'sample','header','header_rows 2, should be 1'),
 (297,6049,'extra','critical','high/intermediate/low risk criteria merged into one cell; "Invasive (<72H)" and "Noninvasive test" merged; 4 words in no cell'),
 (297,6043,'extra','critical','"If no contre-indication" (ACE/ARB) moved into the Betablocker cell; rows 10-11 broken'),
 (287,5837,'extra','critical','TIMI STEMI score completely scrambled'),
 (461,9197,'extra','critical','VTE prophylaxis Table 8: criteria and management interleaved across rows/cells; columns merged'),
 (157,3157,'extra','critical','"Mouth to stoma" moved from the Circulation row to the Defibrillation row'),
 (296,6030,'extra','critical','two independent side-by-side tables merged; rows pair unrelated values'),
 (466,9275,'extra','critical','"sildenafil)" merged into the "Diuretics" section row; footer row merged'),
 (465,9273,'extra','header','header_rows = 4'),
]
wr('t07_eye_findings.csv',['page','table','found_in','severity','problem'],tables)
cont=[(85,86,'1822 -> 1824','false link'),(190,191,'3785 -> 3788','false link (heading to body)'),(456,457,'9103 -> 9107','false link'),
      (80,81,'table 1716 -> 1730','false link (WFNS scale to ICH score), columns differ'),(157,158,'table 3157 -> 3164','false link (a new ACLS table)'),
      (296,297,'table 6041 -> 6043','column count 2 vs 3'),(460,461,'table, 3 vs 2 columns','column count differs; the print has an empty third column')]
wr('t06_eye_continuations.csv',['from_page','to_page','link','problem'],cont)
order=[(12,'one merged region "Hemoglobin Hemoglobin A1c" breaks abbreviation/meaning pairs'),(167,'ruled table not detected; row labels CPR/Defibrillate fall mid-content'),
 (340,'table 9377 (order parent+0.5) comes before 17 flowchart texts although it is at the page bottom'),(353,'table 9378 comes before the title above it')]+[(p,'flowchart: multi-line boxes interleaved row by row') for p in (299,334,336,408,418,437,438,439)]
wr('t06_eye_page_order.csv',['page','problem'],sorted(order))
sha=''.join(open(f'{T}/sha256_before.txt'))
def md(rows,head):
    esc=lambda x:str(x).replace('|','\\|').replace('\n',' ')
    return '| '+' | '.join(head)+' |\n|'+'---|'*len(head)+'\n'+''.join('| '+' | '.join(esc(x) for x in r)+' |\n' for r in rows)
SUMMARY=md([
 (1,'File and schema','9,385 lines, 474 pages','13','FAIL (minor)'),
 (2,'Completeness','474 pages; 115,257 Poppler words vs 116,668 map words; also pdfium','0 characters missing; 1 wrong glyph on p437; 16 words outside cells; glyph substitutions pp447-458; pp4-8 have no text','FAIL'),
 (3,'Numbers with units / signs','2,201 pairs; 558 < > signs on the render','9 pairs split or separated; 4 printed >= stored as >','FAIL (critical)'),
 (4,'Characters','201,550 strings; 118 superscript spans','0 private-use, 0 U+FFFD, 0 superscripts missed; newlines in 32 ocr_text; 3 non-NFC; 1 cell with false superscripts; stale words_inside','FAIL'),
 (5,'Positions','200 words, 200 cells, 50 figures; all boxes; also all 116,684 words and all boxed cells','sample: words 0, cells 2, figures 0; all: 1 word, 12 cells; 5 boxes off page; 5 cells outside table box; 30 overlapping cell pairs','FAIL'),
 (6,'Order and continuity','11,213 containers; 474 pages (all 56 differing viewed); 33 continuation links','656 containers (622 list markers, 34 other); 12 pages wrong order; 5 false links; 2 more column mismatches; 0 section crossings','FAIL'),
 (7,'Tables','162 tables, 3,816 cells; 15 random auto tables (+93 others at sheet size)','15-sample: 5 wrong content/structure (33%), 7 with any error (47%); 7 more serious errors outside the sample; 17 words in no cell; 1 broken grid; 1 of 25 references changed','FAIL (critical)'),
 (8,'Figures','166 figures; 95 real captions; 20 random by eye','0 (notes only)','PASS'),
 (9,'References and links','1,293 links; 24 body mentions','0 bad links; 4 mentions unresolved + 1 only to a text line; no refs entry for any Table mention; 1 false ref','FAIL'),
 (10,'Sections','51 sections, 461 footers, 13 starts viewed','1 footer (p284, already in errata)','PASS'),
 (11,'Excluded','911 excluded regions; 2 hidden regions','0 tables/clinical numbers excluded; 1 hidden text counted as content (p237)','FAIL (minor)'),
 (12,'Errata','29 rows; p414/p424 duplicate_of','0','PASS'),
 (13,'Reproducibility','2 builder runs, 15 hashes','0','PASS'),
 (14,'Visual check','10 pages','4 pages show defects (p157, p296, p340, p355)','FAIL'),
],['#','Test','Checked','Failed','Result'])
split=[(r['page'],r['pdf_pair'],r['why'],r['text1'][:90]) for r in rd('t03_split_pairs.csv')]
under=[(r['page'],r['region_id'],r['map_word'],'printed with an underline, i.e. >=') for r in rd('t03_underlined_comparators.csv')]
inreg=[(r['page'],r['region_id'],r['cell'],r['class'],r['map_order'][:90]) for r in rd('t06_inregion_order.csv') if r['class']!='only list marker/number moved from the start']
geo=rd('t05_geometry.csv')
cells=[(r['page'],r['table'],r['row'],r['col'],r['stored'][:40],r['read_in_box'][:40]) for r in rd('t05_cells_all_mismatch.csv')]
outw=collections.defaultdict(list)
for r in rd('t02_words_outside_cells.csv'): outw[r['page']].append(r['word'])
mdpages=sorted({int(r['page']) for r in rd('t06_page_order_differs.csv')})
rep=f"""# Independent test of out/map_filled_v1.jsonl (2026-12-08)

Report only: no project file was changed (sha256 and a size/mtime listing of out/ are the same before and after).
Independent engines: pypdfium2 5.15.2 and Poppler 26.12.0. All files named below are in out/test_v1/.

## Summary

{SUMMARY}
Seeds: positions 20261208 (words), 20261209 (cells), 20261210 (figures); 15 auto tables 20261209; 20 figures 20261210; section starts 20261211; visual pages 20261212 (p67, p97, p157, p164, p174).

## Most serious failures

1. Auto tables are labelled verified "auto" although many are wrong (test 7), including risk scores, drug-dose and prophylaxis tables.
2. p333 table 6651 (>=180, >=110, >=140) and p335 table 6710 (grade >=4) are stored with ">" (test 3).
3. p437 region 8657: an up-arrow on Y is decoded as a bullet, so the direction of change is lost (test 2).
4. Doses and thresholds separated from their numbers by word order (tests 3 and 6; e.g. p72, p86, p140, p253, p329, p452).
5. False continuation links join unrelated text or tables (test 6).

## Failures by test

### 1. Schema
13 picture regions on pp4-8 (ids 32-44, all excluded) have text = null (t01_failures.csv). Observation: parent_id / caption_of / continues_from keys are omitted rather than null on most regions; docling_ref is absent on 41 (as in the input). No input field of page_text_v6 changed. 8 new ids 9377-9384.

### 2. Completeness
Method: compared per page with both engines (characters, numbers, tokens). text_inside lines were counted only when no text region on that page holds them (0 such lines), so nothing is counted twice. Number differences on 9 pages (53,72,74,75,180,190,280,282,405) are ^ mark artefacts of the comparison; token differences are tokenisation artefacts.
- p437 region 8657: text "•Y, ↑X", print shows an up-arrow before both Y and X.
- pp447-456 (9 pages): the Wingdings2 pointing hand is written as Greek capital epsilon (about 29 times). p458 table 9138: checked box written as a bullet (meaning kept). Other Wingdings (arrow pp446-447, clock numerals p54 etc.) flattened to a bullet.
- words_outside_cells (reported separately): {'; '.join(f'p{p}: {len(w)} words ({" ".join(w)})' for p,w in outw.items())}.
- pp4-8 (scans) carry no text at all (excluded).

### 3. Numbers with units and signs
{md(split,['page','pair in PDF','problem','map text'])}
Comparators:
{md(under,['page','table','map word','print'])}

### 4. Characters
- Control characters: only line feeds, in 32 ocr_text strings (text_inside also uses newlines).
- Not NFC: p301 region 6150 (3 strings: Medecine, College with accents); excluded.csv is not NFC either.
- p435 table 8630: false superscripts "^25 ^to ^50 ^mg ^orally".
- Table words_inside keeps old unmarked text (p282 table 5717: ">50x109", ">150x109/L").
- ocr_text (search only): p217 region 4312 contains model control tokens such as <|box_end|>; 23 figures have repetition loops.
- 10^9 on p72, p74, p75, p280 is correct.
Full list: t04_bad_chars.csv, t04_superscripts.csv.

### 5. Positions
- Sample cell failures: p287 table 5837 r3c2 (empty, box holds "4 5") and r0c1 (box holds "Add toScore").
- Only word mismatch in the document: p437 region 8657.
{md(cells,['page','table','row','col','stored','read in box'])}
(p341 'n' is a clipped glyph that is not printed; intended.)
- 1,377 cells in 34 tables have no box: NOT position-checked.
- Figures: sizes within 3 px; mean pixel difference median 2.18, max 11.21 (p166 r3254, looked at: same content, rendering difference).
- Boxes outside the page: pp4-8 pdf_image regions 32, 35, 38, 40, 42 (842x595 frame on a 595x842 rotated page).
- Cells outside grid_box: p266 5363. Outside l/t/r/b: p56 1215, p266 5363, p296 6041 (grid_box deliberately larger).
- 30 overlapping cell pairs in tables 5363, 5501, 5837, 6032, 6043, 6049, 9138 (21 overlap by more than 3 pt both ways). Details: t05_geometry.csv.

### 6. Order and continuity
Order inside regions/cells (656 of 11,213 differ from print): 622 are only a list marker or number moved (e.g. p16). The other 34 (some are benign layout, e.g. dot leaders on p9):
{md(inreg,['page','region','cell','class','map order'])}
Page order: {len(mdpages)} pages differ from Poppler, all viewed as thumbnails: {', '.join(map(str,mdpages))}. Real problems (the others are Poppler blocking artefacts or acceptable):
{md(sorted(order),['page','problem'])}
Continuations:
{md(cont,['from','to','link','problem'])}
Missing links noticed (not required): p49->50 (1070->1072), p56->57 (1220->1222).

### 7. Tables
- Words inside a table box but in no cell: 17 (p266 1, p297 table 6049 4, p421 table 8423 12).
- p335 table 6710: overlapping spans / unequal columns. No gaps. All 14 header_from targets are real header rows. tables_v2 vs map: 0 differences.
- References: 24 of 25 identical to out/tables_3a; p296 6041 differs (oxygen row added in step 3c) but is still labelled "reference".
- All image-table cells are verified false; 5 image reference tables have table-level verified "reference".
- 15 sampled auto tables: 273/5501, 460/9193, 426/8449, 296/6032, 315/6344, 342/6873, 435/8630, 269/5392, 406/8144, 404/8107, 290/5908, 417/8322, 464/9261, 49/1070, 207/4073.
{md([(a,b,c,d,e) for a,b,c,d,e in tables],['page','table','found in','severity','problem'])}
The 93 auto tables outside the sample were viewed at contact-sheet resolution only, so the "extra" list is a lower bound. Many other header_rows = 0 on printed headers were not counted. p90 ("Table 1_ Etiology...") and p167 print ruled tables that are not table regions.

### 8. Figures
All 166 have readable image files. 60 real captions are in the page text layer, 33 are printed in the image; p385 captions of 7797/7798 are printed on the page but outside their own crop (text has a stray "(Ao )"). p293 5983 and p330 6610 take captions from the next page (those two pages were not looked at). No evidence that OCR text reached an answer field (provenance cannot be proven). duplicate_of correct. Debatable: p157 3160 box includes the next heading.

### 9. References and links
0 bad targets in 1,293 links; refs and referenced_by agree. Of 24 body mentions:
- p116 2307 "Table 6": no Table 6 in the section (looks like a source-document error).
- p296 table 6041 "Table 3" and "Table 4": the targets are image tables 6051/6052 (p298), which have no caption_text.
- p436 8636 "table 2": no table 2 in the section (source-document error).
- p315 6343 "Table 1": its caption line 6345 is not linked to table 6344.
- The map records refs only for figure/algorithm/graphic: 13 of the 24 mentions (all Table mentions and p309 "Algorithm 3-") have no refs entry.
- p203 4011: a false ref "fig1" taken from a URL (status unresolved).
Full list: t09_mentions.csv. "Caption itself" occurrences were not counted as mentions.

### 10. Sections
The table of contents was parsed independently (51 entries, all agree with sections.json). Each section starts at its heading, first on its page, on printed page + 13. Starts viewed: 89, 108, 120, 206, 266, 276, 285, 293, 306, 384, 392, 417, 432. p284 footer prints 288 (expected 271; in errata). 286 non-excluded regions on pp11-15 have a section title (Abbreviation, Introduction) but no section number (front matter, outside the 51).

### 11. Excluded
No table is excluded. The 26 excluded pictures / unit-like hits are 22 pictures of class "other" on pp1-8 and 4 citation lines. excluded.csv matches the map (911). excluded_protected.csv: 3 tables, correctly not excluded.
- p237 region 4730 "VIII." is hidden_under_picture (painted under the image) but is not excluded and is also the text_inside of picture 4731. p16 region 373 is correctly excluded.

### 12. Errata
All 29 rows point to existing pages/regions; the 28 older rows are unchanged from the .before copy; printed text is kept. p194 "GCS = 9-163" exists only in the image (confirmed). p355: confirmed on Poppler and pdfium renders. p414/p424: duplicate_of set both for pictures and tables; 58 cells identical and equal to the images viewed.
Not failures, but not in the p355 row: the truncated label "Multi-professional d", "CRT-P/0", "defidency". Drug labels on p355 (ACE-I/ARNI, BB, MRA, SGLT2i, Diu(retics), Digoxin, CABG, Hydralazine/ISDN, ARB) are raster only, so the map has no text for them (ocr_text is empty), and region 7137 reads "S R with LBBB / 50 ms" with no damage flag on the region itself (only on picture 7132). Also seen: p194 "Severe heeead injury", p437 "Invection (TB)".

### 13. Reproducibility
Two runs (repro/, repro2/): map_filled_v1.jsonl, excluded.csv, excluded_protected.csv and report.json byte-identical to the delivered files. The errata-append step runs only for outdir "out" and was not exercised.

sha256 of inputs, outputs and builder (unchanged after testing):
```
{sha}```

### 14. Visual check (figs/t14_*.png)
p115, p116, p67, p97, p164, p174: no problem seen. p157: "Mouth to stoma" in the wrong row; picture box includes a heading. p296: table 6030 merges two tables, 6032 scrambled, "SpO2 < 90%" ordered before "1. Oxygen:". p340: table 9377 ordered before the flowchart texts. p355: damaged in the PDF; raster labels have no text.

## What was NOT tested
- Cell content of image tables against their images (only the errata items and the p414/p424 tables were looked at).
- Position of the 1,377 cells without boxes.
- The 93 non-sampled auto tables cell by cell (sheet resolution only); header_rows errors not systematically counted.
- Page order of the 418 pages that agree with Poppler; flowchart internal order judged from thumbnails only.
- Accuracy of ocr_text; the next-page captions of p293/p330.
- Text of the scanned pages 4-8; content of the excluded front-page pictures.
- Whether tables or continuation links are missing (only those noticed are listed).
- No clinical review and no systematic search for further source-document errors.
"""
open(f'{T}/REPORT.md','w').write(rep)
print(len(rep))
