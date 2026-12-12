#!/usr/bin/env python
"""Search designs that were compared before choosing split mode + reranker (held-out queries, success as in
search/evaluate.py, even sections).

  base only            base BGE-M3 for sections and inside the section
  ft-all only          the fine-tuned model for both (+ reranker)
  split, no reranker   base for sections, ft-all inside
  split + reranker     the kept design
  split, ft-odd        ft-odd (fine-tuned on odd sections only) inside: the even test sections were never trained on

Outcome: ft-all alone loses the section of new questions (km 88% vs 96% in the top 3), base alone ranks worse inside
the section (km in-bank 92.6 vs 96.2%), so split mode. The reranker adds 0.4 points or less but stays: it is cheap
(5 short pairs). ft-odd scores nearly like ft-all, so the fine-tune generalises to sections it never saw.

    <emb python> -m offline.search.finetune --only-odd       (once, GPU)
    <emb python> offline/extra-experiments/search_variants.py
-> out/offline/search/extra/search_variants.md
"""
import os, pickle, sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from offline.common import ALL_LANGS, SEARCH, log, write_text
from offline.search import evaluate as E

OUT_DIR = os.path.join(SEARCH, "extra")


def success(b, f, p_sec, p_in, cache):
    SS = b.idx.section_scores(b.scores(p_sec), b.parts[3], p_sec["lam"])
    in3 = E.in_top3(b.idx, SS, b.tsec)
    S, right3 = f.scores(p_in), np.zeros(len(b.texts), bool)
    for k in np.where(np.isin(f.kind, E.KINDS))[0]:
        js = E.shown(f, S, k, p_in, cache)
        right3[k] = f.right([k] * len(js), js).any()
    ok = np.where(np.isin(f.kind, E.KINDS[:2]), in3 & right3, in3)
    return {kd: ok[f.test & (f.kind == kd)].mean() for kd in E.KINDS}


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    E.MODELS["ft-odd"] = os.path.join(SEARCH, "model.ft-odd")
    data = E.load_data()
    E.embed(data, "ft-odd")
    vec = {m: dict(np.load(os.path.join(SEARCH, f"vec.{m}.npz"))) for m in ("base", "ft-all", "ft-odd")}
    cache_path = os.path.join(SEARCH, "rerank.pkl")
    cache = pickle.load(open(cache_path, "rb"))
    ce = None
    L = ["# Search designs (held-out success, even sections)", "", "| lang | design | " + " | ".join(E.KINDS) + " |",
         "|---|---|" + "---|" * len(E.KINDS)]
    for l in ALL_LANGS:
        d = {m: E.LangData(data, l, vec[m]) for m in vec}
        sec = {m: E.tune_section(d[m]) for m in ("base", "ft-all")}
        inside = {m: E.tune_inside(d[m]) for m in vec}
        for m in ("ft-all", "ft-odd"):
            S = d[m].scores(inside[m])
            ce = E.fill_rerank_cache(d[m], S, l, data["qa"], cache.setdefault(l, {}), ce)
            inside[m]["rho"] = E.tune_rho(d[m], S, inside[m], cache[l])
        pickle.dump(cache, open(cache_path, "wb"))
        designs = {"base only": ("base", "base", inside["base"]),
                   "ft-all only": ("ft-all", "ft-all", inside["ft-all"]),
                   "split, no reranker": ("base", "ft-all", {**inside["ft-all"], "rho": 0.0}),
                   "split + reranker (kept)": ("base", "ft-all", inside["ft-all"]),
                   "split, ft-odd inside": ("base", "ft-odd", inside["ft-odd"])}
        for name, (ms, mi, p) in designs.items():
            r = success(d[ms], d[mi], sec[ms], p, cache[l])
            L.append(f"| {l} | {name} | " + " | ".join(f"{r[kd]:.3f}" for kd in E.KINDS) + " |")
        log(f"{l} done")
    write_text(os.path.join(OUT_DIR, "search_variants.md"), L)
    print("\n".join(L))


if __name__ == "__main__":
    main()
