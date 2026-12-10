#!/usr/bin/env python
"""Final check of a section-step variant (offline/section_experiments.py) on the expert questions.
    <emb python> offline/expert_sections.py --variant "sec-tuned + chunk-ce"   [--variant current ...]
 -> out/offline/validation/sections.<variant>.json, printed table

Only the section step changes; inside the true section the shown questions and their SEA-LION grades are those of
retrieved.v2.json / judged.json (stage 2 is fixed in the experiment), so no regrading is needed.
Success (app design): true section among the 3 AND (a `full` answer among the 3 shown questions, or the bank holds
no `full` answer for that question). Headline = the ORIGINAL expert questions (English, the expert's Khmer).
Params per language come from out/offline/search/section_experiments.<lang>.json (tuned on odd bank sections only).
"""
import argparse, json, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search as SR  # noqa: E402
from expert_common import rj  # noqa: E402
from validate_expert import build_index, RERANKER, OWN_CACHE
LANGS = ["en", "km", "lo", "vi"]  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SD = os.path.join(ROOT, "out", "offline", "search")
N_CHUNKS = 20


def topk_scores(idx, S, chk, lam, k=3):
    SI = np.stack([(-np.sort(-S[:, idx.isec == s], 1)[:, :k]).mean(1) for s in idx.secs], 1)
    SP = np.stack([chk[:, idx.csec == s].max(1) if (idx.csec == s).any() else np.full(len(chk), -1.0)
                   for s in idx.secs], 1)
    return SI + lam * SP


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", action="append", required=True)
    a = ap.parse_args()
    import torch
    from sentence_transformers import CrossEncoder, SentenceTransformer
    R = rj("retrieved.v2.json")
    J = rj("judged.json")
    bank = [json.loads(l) for l in open(os.path.join(ROOT, R["bank"]), encoding="utf-8")]
    chunks = [json.loads(l) for l in open(os.path.join(ROOT, "out/offline/chunks_256.translated.jsonl"), encoding="utf-8")]
    cmap = {c["chunk_id"]: c for c in chunks}
    V = {(p["id"], p["answer"]): p["verdict"] for p in J["pairs"]}
    ans2 = {r["answer"]["en"] for r in bank}
    covered = {p["id"] for p in J["pairs"] if p["verdict"] == "full" and p["answer"] in ans2}
    results = R["results"]
    base = SentenceTransformer("BAAI/bge-m3", cache_folder="/scratch/__USERNAME__/hf_cache/hub", device="cuda")
    ce = CrossEncoder(RERANKER, cache_folder=OWN_CACHE, device="cuda", max_length=512, model_kwargs={"dtype": torch.float16})
    eq_groups = SR.answer_groups(base.encode([r["answer"]["en"] for r in bank], batch_size=128, normalize_embeddings=True))
    top3 = {v: {} for v in a.variant}
    for l in LANGS:
        params = json.load(open(os.path.join(SD, f"section_experiments.{l}.json")))[l]
        qi = [i for i, q in enumerate(results) if q["lang"] == l]
        if not qi:
            continue
        idx, _ = build_index(base, bank, chunks, l, eq_groups)
        texts = [results[i]["text"] for i in qi]
        qv = base.encode(texts, normalize_embeddings=True, convert_to_numpy=True).astype(np.float32)
        dense, lex, ans, chk = idx.parts(qv, texts)
        CE = None
        for v in a.variant:
            p = params[v]["params"]
            if v == "chunk-ce only" or "chunk-ce" in v:
                if CE is None:
                    tc = np.argsort(-chk, 1)[:, :N_CHUNKS]
                    spos = {s: k for k, s in enumerate(idx.secs)}
                    CE = np.zeros((len(qi), len(idx.secs)), np.float32)
                    pairs = [(r, c) for r, row in enumerate(tc) for c in row]
                    sc = ce.predict([(texts[r], cmap[idx.chunk_ids[c]].get(f"text_{l}") or cmap[idx.chunk_ids[c]]["text_en"])
                                     for r, c in pairs], batch_size=64, activation_fn=torch.nn.Sigmoid(), show_progress_bar=False)
                    for (r, c), s in zip(pairs, sc):
                        k = spos.get(idx.csec[c])
                        if k is not None:
                            CE[r, k] = max(CE[r, k], float(s))
            if v == "chunk-ce only":
                SS = CE
            else:
                S = idx.item_scores(dense, lex, ans, chk, p["w"], p["beta"], p["gamma"])
                SS = topk_scores(idx, S, chk, p["lam"]) if v.startswith("topk") else idx.section_scores(S, chk, p["lam"])
                if "rho_c" in p:
                    SS = SS + p["rho_c"] * CE
            for row, i in zip(SS, qi):
                top3[v][i] = [int(s) for s in idx.secs[np.argsort(-row)[:3]]]
    groups = [("original EN", lambda q: q["kind"] == "original"), ("expert KM", lambda q: q["kind"] == "original_expert_km"),
              ("EN rewordings", lambda q: q["lang"] == "en" and q["kind"].startswith("reword")),
              ("SEA-LION km/lo/vi", lambda q: q["kind"].endswith("_sealion")), ("all", lambda q: True)]
    full_shown = {i: any(V.get((q["id"], s["answer"])) == "full" for s in q.get("shown", [])) for i, q in enumerate(results)}
    print("| variant | " + " | ".join(f"{g} sec@3 / success" for g, _ in groups) + " |")
    print("|---|" + "---|" * len(groups))
    rows = [("current (retrieved.v2.json)", {i: q["sections_top3"] for i, q in enumerate(results)})] + list(top3.items())
    for v, t3 in rows:
        cells, fails = [], []
        for g, f in groups:
            ii = [i for i, q in enumerate(results) if f(q)]
            s3 = [results[i]["true_section"] in t3[i] for i in ii]
            ok = [x and (full_shown[i] or results[i]["id"] not in covered) for x, i in zip(s3, ii)]
            cells.append(f"{sum(s3)}/{len(ii)} / **{sum(ok)}/{len(ii)}**")
            if g in ("original EN", "expert KM"):
                fails += [f"{g[:2]}:Q{results[i]['id']}" for o, i in zip(ok, ii) if not o]
        print(f"| {v} | " + " | ".join(cells) + f" |  fails: {' '.join(fails)}")
        json.dump({str(i): t for i, t in t3.items()}, open(os.path.join(ROOT, "out/offline/validation",
                  f"sections.{v.replace(' ', '_').replace('+', 'plus')}.json"), "w"))


if __name__ == "__main__":
    main()
