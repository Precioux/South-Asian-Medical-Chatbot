#!/usr/bin/env python
"""Convert the phase-2 handoff chunks into the chunk format the offline pipeline reads.

Only chunks with printed text are kept. Figure chunks (their content is in the picture), image-only tables and front
matter without a section (abbreviations, introduction) are dropped; `search_text`, the unverified OCR of figures, is
never used. Each chunk gets a citation with its printed page, and the handoff's errata ids go to metadata.errata_ids
so the app can warn when an answer comes from such a chunk.

    python -m offline.translation.prepare_chunks
In:  guideline_extraction_pipeline/out/handoff_part2/chunks_v10_256.jsonl     Out: config.yaml offline.chunks (out/phase2/chunks_256.jsonl)
"""
import collections, os

from offline.common import ROOT, read_config, read_jsonl, write_jsonl

SRC = os.path.join(ROOT, "guideline_extraction_pipeline/out/handoff_part2/chunks_v10_256.jsonl")


def convert(c):
    pp = c["printed_pages"]
    pages = f"p. {pp[0]}" if len(pp) == 1 else f"pp. {pp[0]}–{pp[-1]}"
    return {"chunk_id": c["chunk_id"], "chapter": c["chapter"], "section_number": c["section_number"],
            "section_title": c["section_title"], "subsection": None, "pages": c["pdf_pages"],
            "source_type": "body_text" if c["type"] == "text" else "table", "text_en": c["text"],
            "text_km": None, "text_lo": None, "text_vi": None, "embed_text_en": c["embed_text"],
            "citation": f"Ch. {c['chapter']} §{c['section_number']} {c['section_title']}, {pages}",
            "source": "phase2_v10", "block_ids": c["region_ids"], "tokens": c["tokens"], "numbers_verified": True,
            "metadata": {"variant": "256", "printed_pages": pp, "embed_tokens": c["embed_tokens"],
                         "errata_ids": c["errata_ids"], "verified": c["verified"], "flags": c["flags"]}}


def main():
    keep, dropped = [], collections.Counter()
    for c in read_jsonl(SRC):
        why = ("figure" if c["type"] == "figure" else "image_only" if c["show_image_only"]
               else "front_matter" if c["section_number"] is None else None)
        if why:
            dropped[why] += 1
        else:
            keep.append(convert(c))
    write_jsonl(os.path.join(ROOT, read_config()["offline"]["chunks"]), keep)
    print(f"{len(keep)} chunks kept; dropped {dict(dropped)}")


if __name__ == "__main__":
    main()
