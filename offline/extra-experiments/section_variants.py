#!/usr/bin/env python
"""Section step variants that were tried and dropped (held-out queries; tuned on odd sections, reported on even).

  answer-tuned     weights tuned for the answer (the first design) instead of for "section among 3"
  section-tuned    the kept design (search_eval.tune_section)
  top-3 average    mean of the section's 3 best items instead of its best one
  + chunk reranker + rho_c * best bge-reranker-v2-m3 probability among the section's chunks in the query's top 20
  reranker only    sections ranked by that reranker score alone
  + title          + tau * max(cos(query, translated title), cos(query, English title))

Outcome (2026-12-10): section-tuned weights alone got 196/224 expert queries, + chunk reranker 197/224, but the
reranker made one Khmer query ~12x slower on 4 CPU threads (11.3 s vs 0.9 s, int8), so it was dropped. The reranker
alone is worse than the embeddings. Titles got zero weight for en/km and cost 4 expert queries (192/224). Top-3
averaging tied with section-tuned on held-out data.

    <emb python> offline/extra-experiments/section_variants.py      (GPU for the chunk reranker)
-> out/offline/search/extra/section_variants.md
"""
import itertools, os, pickle, sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from offline.common import (ALL_LANGS, OUT, SEARCH, encode, load_embedder, load_reranker, log, read_json, rerank_scores,
                    write_text)
from offline.search import evaluate as E

N_CHUNKS = 20
RHO_C = [0.0, 0.1, 0.2, 0.3, 0.5, 1.0, 2.0]
TAUS = [0.0, 0.1, 0.2, 0.3, 0.5, 0.75, 1.0, 1.5]
OUT_DIR = os.path.join(SEARCH, "extra")


def top3_average(idx, S, chk, lam, k=3):
    best = np.stack([(-np.sort(-S[:, idx.isec == s], 1)[:, :k]).mean(1) for s in idx.secs], 1)
    return best + lam * np.stack([chk[:, idx.csec == s].max(1) for s in idx.secs], 1)


def tuned(b, ks, score_fn):
    """Best (w, beta, gamma, lam) for section@3 on the tune queries ks, for any section score function."""
    best = None
    for w, beta, gamma in itertools.product(E.SECTION_GRID["w"], E.SECTION_GRID["beta"], E.SECTION_GRID["gamma"]):
        S = b.scores({"w": w, "beta": beta, "gamma": gamma})
        for lam in E.SECTION_GRID["lam"]:
            v = E.in_top3(b.idx, score_fn(b.idx, S[ks], b.parts[3][ks], lam), b.tsec[ks]).mean()
            if best is None or v > best[0]:
                best = (v, {"w": w, "beta": beta, "gamma": gamma, "lam": lam})
    return best[1]


def chunk_reranker(b, data, l, ce_holder):
    """Best reranker probability per (query, section) over the query's top N_CHUNKS chunks by cosine (cached)."""
    path = os.path.join(OUT_DIR, f"chunk_ce.{l}.npy")
    if os.path.exists(path):
        return np.load(path)
    ce_holder[0] = ce_holder[0] or load_reranker(max_length=512)
    ks = np.where(np.isin(b.kind, E.KINDS))[0]
    top = np.argsort(-b.parts[3][ks], 1)[:, :N_CHUNKS]
    pairs = [(k, c) for k, row in zip(ks, top) for c in row]
    text = lambda c: data["chunks"][c].get(f"text_{l}") or data["chunks"][c]["text_en"]
    sc = rerank_scores(ce_holder[0], [(b.texts[k], text(c)) for k, c in pairs], bs=128)
    CE = np.zeros((len(b.texts), len(b.idx.secs)), np.float32)
    spos = {s: i for i, s in enumerate(b.idx.secs)}
    for (k, c), s in zip(pairs, sc):
        i = spos[b.idx.csec[c]]
        CE[k, i] = max(CE[k, i], s)
    np.save(path, CE)
    return CE


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    data = E.load_data()
    vec = dict(np.load(os.path.join(SEARCH, "vec.base.npz")))
    titles = {c["section_number"]: c["section_title"] for c in data["chunks"]}
    translated = read_json(os.path.join(OUT, "translate", "titles.json"))
    base, ce_holder = load_embedder(), [None]
    L = ["# Section step variants (dropped)", "", "True section among the 3 shown, even sections.", "",
         "| lang | variant | params | " + " | ".join(E.KINDS) + " |", "|---|---|---|" + "---|" * len(E.KINDS)]
    for l in ALL_LANGS:
        b = E.LangData(data, l, vec)
        tune = np.where(b.tune & np.isin(b.kind, E.KINDS))[0]
        section = lambda p: b.idx.section_scores(b.scores(p), b.parts[3], p["lam"])
        p_sec, p_ans = E.tune_section(b), E.tune_inside(b)
        p_top = tuned(b, tune, top3_average)
        SS, CE = section(p_sec), chunk_reranker(b, data, l, ce_holder)
        sec3 = lambda X, ks: E.in_top3(b.idx, X[ks], b.tsec[ks]).mean()
        rho_c = max(RHO_C, key=lambda r: sec3(SS + r * CE, tune))
        tv_en = encode(base, [titles[s] for s in b.idx.secs])
        tv = tv_en if l == "en" else encode(base, [translated[l].get(titles[s], titles[s]) for s in b.idx.secs])
        T = np.maximum(b.qv @ tv.T, b.qv @ tv_en.T)
        tau = max(TAUS, key=lambda t: (sec3(SS + t * T, tune), -t))
        variants = {"answer-tuned": (p_ans, section(p_ans)), "section-tuned (kept)": (p_sec, SS),
                    "top-3 average": (p_top, top3_average(b.idx, b.scores(p_top), b.parts[3], p_top["lam"])),
                    "+ chunk reranker": ({"rho_c": rho_c}, SS + rho_c * CE), "reranker only": ({}, CE),
                    "+ title": ({"tau": tau}, SS + tau * T)}
        for name, (p, X) in variants.items():
            v = E.in_top3(b.idx, X, b.tsec)
            L.append(f"| {l} | {name} | `{p}` | " + " | ".join(f"{v[b.test & (b.kind == kd)].mean():.3f}" for kd in E.KINDS) + " |")
        log(f"{l} done")
    write_text(os.path.join(OUT_DIR, "section_variants.md"), L)
    print("\n".join(L))


if __name__ == "__main__":
    main()
