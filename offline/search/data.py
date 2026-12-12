#!/usr/bin/env python
"""Test queries for the search, held out from the bank so nothing leaks (search/finetune.py and search/evaluate.py).

Split, seed 0, per chunk:
  new      20% of the items of every chunk with >= 3 items are removed from the bank in every language. Their question
           is a "new" query: the guideline covers it but the bank does not, so the right outcome is the section page
           (or an equivalent stored answer).
  in_bank  for every other item one paraphrase is held out and removed in EVERY language, so no translation of the
           query is left anywhere in the banks. That paraphrase, in each language, is an "in_bank" query.
Both kinds are also reworded by NLLB-3.3B (English via Vietnamese and back), a translator the bank never saw: the
closest stand-in for how a real health worker's wording differs from the bank's. Out-of-scope queries are the 57
real ones in data/negatives.json (25 paediatric questions from other guidelines, 32 off-topic or unsafe).
Weights are later tuned on odd sections and reported on even sections.

    <emb python> -m offline.search.data         (GPU for NLLB)
-> out/offline/search/split.json, nllb.json, answers_en.npy / .json (English answer vectors, for answer groups)
"""
import collections, os, random

import numpy as np

from offline.common import ALL_LANGS, NLLB_MODEL, QA, Nllb, SEARCH, encode, load_embedder, log, read_json, read_jsonl, section_of, write_json


def split(qa):
    rnd = random.Random(0)
    by_chunk = collections.defaultdict(list)
    for r in qa:
        by_chunk[r["chunk_id"]].append(r)
    items, queries = {}, {l: [] for l in ALL_LANGS}
    for cid in sorted(by_chunk):
        rs = sorted(by_chunk[cid], key=lambda r: r["qa_id"])
        rnd.shuffle(rs)
        n_new = round(0.2 * len(rs)) if len(rs) >= 3 else 0
        for n, r in enumerate(rs):
            new, npar = n < n_new, len(r["paraphrases"]["en"])
            hold = None if new or npar == 0 else rnd.randrange(npar)
            items[r["qa_id"]] = {"chunk": cid, "section": section_of(cid), "pool": not new, "hold": hold}
            for l in (l for l in ALL_LANGS if l in r["question"]):
                if new:
                    queries[l].append(["new_sealion", r["qa_id"], r["question"][l]])
                elif hold is not None and len(r["paraphrases"].get(l, [])) == npar:
                    queries[l].append(["in_bank", r["qa_id"], r["paraphrases"][l][hold]])
    write_json(os.path.join(SEARCH, "split.json"), {"items": items, "queries": queries}, indent=None)
    log(f"split: {sum(v['pool'] for v in items.values())} bank items, {sum(not v['pool'] for v in items.values())} new")
    return items


def nllb_queries(qa, items):
    """English source of every test query -> km/lo/vi, and back to English via vi. Cached per source text."""
    path = os.path.join(SEARCH, "nllb.json")
    src = {q: qa[q]["question"]["en"] if not it["pool"] else qa[q]["paraphrases"]["en"][it["hold"]]
           for q, it in items.items() if not it["pool"] or it["hold"] is not None}
    cache = read_json(path, {"src": {}, "t": {l: {} for l in ALL_LANGS}})
    todo = sorted(q for q in src if cache["src"].get(q) != src[q])
    if todo:
        nllb = Nllb()
        en = [src[q] for q in todo]
        for l in ("km", "lo", "vi"):
            cache["t"][l].update(zip(todo, nllb(en, "en", l)))
        cache["t"]["en"].update(zip(todo, nllb([cache["t"]["vi"][q] for q in todo], "vi", "en")))
        cache["src"].update({q: src[q] for q in todo})
        write_json(path, cache, indent=None)
    log(f"{NLLB_MODEL}: {len(src)} sources ({len(todo)} new)")


def main():
    rows = read_jsonl(QA)
    items = split(rows)
    nllb_queries({r["qa_id"]: r for r in rows}, items)
    if not os.path.exists(os.path.join(SEARCH, "answers_en.npy")):
        np.save(os.path.join(SEARCH, "answers_en.npy"), encode(load_embedder(), [r["answer"]["en"] for r in rows]))
        write_json(os.path.join(SEARCH, "answers_en.json"), [r["qa_id"] for r in rows], indent=None)


if __name__ == "__main__":
    main()
