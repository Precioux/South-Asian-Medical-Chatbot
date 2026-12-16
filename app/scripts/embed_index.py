#!/usr/bin/env python3
"""Compute BGE-M3 vectors for every text the online search compares against (step 2).

    python scripts/embed_index.py            # all bank wordings + answers + chunks + evaluation queries (~45k texts)
    python scripts/embed_index.py --serve    # only what the server needs (skip evaluation-only wordings)

Writes data/dense/BAAI__bge-m3/{texts.json, vectors.npy}. Work is saved in blocks under parts/, so an interrupted run
continues where it stopped. Uses the Apple GPU (mps) on a Mac, CUDA if present, else CPU.
"""
import argparse, json, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from service.dense import ENCODER, pick_device, store_dir  # noqa: E402
from service.engine import DATA, chunk_text, load_corpus, wordings  # noqa: E402

BLOCK = 1024


def collect(serve_only):
    chunks, bank, sections = load_corpus()
    texts = []
    for r in bank:
        texts += wordings(r, "en")
        texts.append(r["answer"]["en"])
    texts += [chunk_text(c, sections) for c in chunks]
    if not serve_only:
        sp = json.load(open(os.path.join(DATA, "eval", "split.json"), encoding="utf-8"))
        texts += [t for _, _, t in sp["queries"]["en"]] + list(sp["negatives"]["en"])
        nl = os.path.join(DATA, "eval", "nllb_en.json")
        if os.path.exists(nl):
            texts += list(json.load(open(nl, encoding="utf-8"))["en"].values())
    return list(dict.fromkeys(t for t in texts if t and t.strip()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--serve", action="store_true")
    ap.add_argument("--batch", type=int, default=32)
    a = ap.parse_args()
    texts = collect(a.serve)
    out = store_dir(DATA, ENCODER)
    parts = os.path.join(out, "parts")
    os.makedirs(parts, exist_ok=True)
    # blocks are defined over the sorted text list, so a rerun maps to the same blocks
    texts = sorted(texts)
    nblk = (len(texts) + BLOCK - 1) // BLOCK
    todo = [b for b in range(nblk) if not os.path.exists(os.path.join(parts, f"{b:04d}.npy"))]
    # vectors already saved (by an earlier run, or copied from another copy of this folder) are reused
    tj, vn = os.path.join(out, "texts.json"), os.path.join(out, "vectors.npy")
    if todo and os.path.exists(tj) and os.path.exists(vn):
        old_t, old_v = json.load(open(tj, encoding="utf-8")), np.load(vn)
        if len(old_t) == len(old_v):
            at = {t: i for i, t in enumerate(old_t)}
            reused = []
            for b in todo:
                blk = texts[b * BLOCK:(b + 1) * BLOCK]
                if all(t in at for t in blk):
                    np.save(os.path.join(parts, f"{b:04d}.npy"), old_v[[at[t] for t in blk]].astype(np.float16))
                    reused.append(b)
            todo = [b for b in todo if b not in set(reused)]
            if reused:
                print(f"reused saved vectors for {len(reused)} blocks", flush=True)
    dev = pick_device()
    print(f"{len(texts)} texts in {nblk} blocks, {len(todo)} to do, model {ENCODER} on {dev}", flush=True)
    if todo:
        from sentence_transformers import SentenceTransformer
        m = SentenceTransformer(ENCODER, device=dev)
        m.max_seq_length = 512
        t0 = time.time()
        for n, b in enumerate(todo):
            blk = texts[b * BLOCK:(b + 1) * BLOCK]
            v = m.encode(blk, batch_size=a.batch, normalize_embeddings=True, convert_to_numpy=True,
                         show_progress_bar=False)
            np.save(os.path.join(parts, f"{b:04d}.npy"), v.astype(np.float16))
            el = time.time() - t0
            print(f"block {b + 1}/{nblk}  {(n + 1) * BLOCK / el:.0f} texts/s  ~{el / (n + 1) * (len(todo) - n - 1) / 60:.1f} min left",
                  flush=True)
    V = np.concatenate([np.load(os.path.join(parts, f"{b:04d}.npy")) for b in range(nblk)])
    assert len(V) == len(texts)
    np.save(os.path.join(out, "vectors.npy"), V)
    json.dump(texts, open(os.path.join(out, "texts.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print(f"saved {V.shape} to {out}")


if __name__ == "__main__":
    main()
