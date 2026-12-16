#!/usr/bin/env python3
"""BGE-M3 vectors for the offline search in Khmer, Lao and Vietnamese (English uses the online store already).

    python scripts/embed_offline.py                     # km, lo, vi: every bank wording + the test questions
    python scripts/embed_offline.py --langs km --serve  # only the bank wordings (what the server needs)
    python scripts/embed_offline.py --extra --langs en,km,lo,vi   # stored answers + guideline passages (section flow)

Per language: about 17,000 bank wordings, plus about 11,000 test questions (team split, NLLB rewordings, the 57
out-of-scope questions). Writes data/dense/BAAI__bge-m3/lang_<lang>/{texts.json, vectors.npy}. Work is saved in
blocks, so a stopped run continues where it stopped. Uses the Apple GPU (mps) on a Mac, CUDA if present, else CPU.
"""
import argparse, hashlib, json, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from service.dense import ENCODER, pick_device  # noqa: E402
from service.engine import DATA, load_corpus, wordings  # noqa: E402
from service.offline import answer_text, extra_store_dir, lang_store_dir, passage_text  # noqa: E402

BLOCK = 512


def collect_extra(lang):
    """Every stored answer and every guideline passage in the language (the section flow's answer and passage terms)."""
    chunks, bank, _ = load_corpus()
    texts = [answer_text(r, lang) for r in bank if r["question"].get(lang)] + [passage_text(c, lang) for c in chunks]
    return sorted(dict.fromkeys(t for t in texts if t and t.strip()))


def collect(lang, serve_only):
    _, bank, _ = load_corpus()
    texts = []
    for r in bank:
        texts += wordings(r, lang)
    if not serve_only:
        sp = json.load(open(os.path.join(DATA, "eval", "split.json"), encoding="utf-8"))
        texts += [t for _, _, t in sp["queries"].get(lang, [])] + list(sp["negatives"].get(lang, []))
        nl = os.path.join(DATA, "eval", "nllb.json")
        if os.path.exists(nl):
            texts += list(json.load(open(nl, encoding="utf-8")).get(lang, {}).values())
    return sorted(dict.fromkeys(t for t in texts if t and t.strip()))


def embed(lang, serve_only, batch, model=None, extra=False):
    texts = collect_extra(lang) if extra else collect(lang, serve_only)
    out = extra_store_dir(DATA, lang) if extra else lang_store_dir(DATA, lang)
    tj, vn = os.path.join(out, "texts.json"), os.path.join(out, "vectors.npy")
    if os.path.exists(tj) and os.path.exists(vn) and set(texts) <= set(json.load(open(tj, encoding="utf-8"))):
        print(f"{lang}: all {len(texts)} texts already have vectors")
        return model
    # parts are tied to this exact text list, so a changed list never reuses misaligned blocks
    fp = hashlib.sha1("\n".join(texts).encode("utf-8")).hexdigest()[:10]
    parts = os.path.join(out, "parts-" + fp)
    os.makedirs(parts, exist_ok=True)
    nblk = (len(texts) + BLOCK - 1) // BLOCK
    todo = [b for b in range(nblk) if not os.path.exists(os.path.join(parts, f"{b:04d}.npy"))]
    dev = pick_device()
    print(f"{lang}: {len(texts)} texts in {nblk} blocks, {len(todo)} to do, {ENCODER} on {dev}", flush=True)
    if todo:
        if model is None:
            from sentence_transformers import SentenceTransformer
            model = SentenceTransformer(ENCODER, device=dev)
            model.max_seq_length = 512
        t0 = time.time()
        for n, b in enumerate(todo):
            blk = texts[b * BLOCK:(b + 1) * BLOCK]
            v = model.encode(blk, batch_size=batch, normalize_embeddings=True, convert_to_numpy=True,
                             show_progress_bar=False)
            np.save(os.path.join(parts, f"{b:04d}.npy"), v.astype(np.float16))
            el = time.time() - t0
            if n % 4 == 3 or n == len(todo) - 1:
                print(f"  {lang} block {n + 1}/{len(todo)}  {(n + 1) * BLOCK / el:.0f} texts/s  "
                      f"~{el / (n + 1) * (len(todo) - n - 1) / 60:.1f} min left", flush=True)
    V = np.concatenate([np.load(os.path.join(parts, f"{b:04d}.npy")) for b in range(nblk)])
    assert len(V) == len(texts)
    np.save(vn, V)
    json.dump(texts, open(tj, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"{lang}: saved {V.shape} to {out}", flush=True)
    return model


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--langs", default="km,lo,vi")
    ap.add_argument("--serve", action="store_true")
    ap.add_argument("--extra", action="store_true", help="answers and passages (English included)")
    ap.add_argument("--batch", type=int, default=32)
    a = ap.parse_args()
    model = None
    for lang in [x for x in a.langs.split(",") if x and (a.extra or x != "en")]:
        model = embed(lang, a.serve, a.batch, model, extra=a.extra)


if __name__ == "__main__":
    main()
