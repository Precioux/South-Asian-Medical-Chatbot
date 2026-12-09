# Printed content in no chunk (step 13)

## p165 (fixed in chunks v7)
Regions 3247 / 3248: two pictures on a page without a text layer, not excluded. Step 3c classed them "other" (text panel), so they got no image, no OCR: chunks s14_..._0033/_0034 had only a generic caption.

## Ink search over the whole document (`ink.py`, result `ink_v7.json`; sheets drawn by `ink_draw.py`)
39 areas on 25 pages are outside every chunk region and every excluded region. p4-8 (rotated, excluded front pages) were not checked. Looked at on the drawn pages (model, by eye):

### Printed words that are in NO chunk (NOT fixed, listed only). All sit inside a picture of a table, outside the table's box
| PDF page | what |
|---|---|
| 34 | notes under the cylinder table: abbreviations "BS - British Standard; ISO ...; psi ..." and the source line (BOC Healthcare) |
| 43 | table title "NATIONAL EARLY WARNING SCORE 2 (NEWS-2)" |
| 47 | table title "Vital Signs Direct Treatment (VSDT)" |
| 159 | title "Doses, Routes, and Uses of Common Drug" |
| 252 | table title "National Early Warning Score 2 (NEWS-2)" |
| 252 | **footnote below the table: "SpO2 scale 2 is used for patient with chronic respiratory failure (high PaCO2)"** (clinical) |
| 298 | abbreviation line under Table 4 (aPTT, CrCl, PCI, SC ...) |

### Not content to add
- p1-3, p284: cover art / chapter contents page (no chunk on purpose).
- Frames, ruling lines and box borders around text that is in chunks: p77, p78, p80, p90, p101, p163, p164, p167, p289, p336, p385, p386, p409, p419, p433 (p34 "Cylinder size" heading is in a chunk).

### Chunks that point at something with nothing to read
- s48_constrictive_pericarditis_0002 / _0004: a drawn arrow only (flag `decorative_no_content`); ids kept.
- s41_mitral_stenosis_ms_0005: no image, but its text is the transcribed Figure 1 caption.

## Not covered by this search
Words inside a region box that no chunk text holds (e.g. a footnote inside the box of an image table), lines smaller than the threshold (60 x 20 px at 200 dpi), and ink closer than 4 pt to a box.
