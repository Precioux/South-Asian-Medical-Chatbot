#!/usr/bin/env python
"""Phase-2 handoff chunks (phase2/out/handoff_part2/chunks_v10_256.jsonl) -> the chunk schema the offline scripts read
(out/phase2/chunks_256.jsonl; config offline.chunks). Only chunks with printed text are kept: figure chunks (content is
in the picture), image-only tables, front matter (Abbreviation, Introduction) are dropped. search_text is never used.
Errata ids go to metadata.errata_ids."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "phase2/out/handoff_part2/chunks_v10_256.jsonl")
OUT = os.path.join(ROOT, "out/phase2/chunks_256.jsonl")
os.makedirs(os.path.dirname(OUT), exist_ok=True)
keep, drop = [], {}
for l in open(SRC, encoding="utf-8"):
    c = json.loads(l)
    why = ("figure" if c["type"] == "figure" else "image_only" if c["show_image_only"]
           else "front_matter" if c["section_number"] is None else None)
    if why:
        drop[why] = drop.get(why, 0) + 1
        continue
    pp = c["printed_pages"]
    pg = f"p. {pp[0]}" if len(pp) == 1 else f"pp. {pp[0]}–{pp[-1]}"
    keep.append({"chunk_id": c["chunk_id"], "chapter": c["chapter"], "section_number": c["section_number"],
                 "section_title": c["section_title"], "subsection": None, "pages": c["pdf_pages"],
                 "source_type": "body_text" if c["type"] == "text" else "table", "text_en": c["text"],
                 "text_km": None, "text_lo": None, "text_vi": None, "embed_text_en": c["embed_text"],
                 "citation": f"Ch. {c['chapter']} §{c['section_number']} {c['section_title']}, {pg}",
                 "source": "phase2_v10", "block_ids": c["region_ids"], "tokens": c["tokens"],
                 "numbers_verified": True,
                 "metadata": {"variant": "256", "printed_pages": pp, "embed_tokens": c["embed_tokens"],
                              "errata_ids": c["errata_ids"], "verified": c["verified"], "flags": c["flags"]}})
with open(OUT, "w", encoding="utf-8") as f:
    for c in keep:
        f.write(json.dumps(c, ensure_ascii=False) + "\n")
print(len(keep), "kept; dropped", drop)
