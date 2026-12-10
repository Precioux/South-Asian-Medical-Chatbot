#!/usr/bin/env python
"""Hierarchical search: make the SECTION step sensitive (it loses 30 of the 38 failed expert queries, 2026-12-10).
    <emb python> offline/section_experiments.py      -> out/offline/search/section_experiments.md / .json

Stage 1 (section) is tuned on its own objective, true section among the 3 shown (odd sections), then stage 2 (inside
the section: ft-all + item rerank, params of results.split-ft-all.json rerank_qa) is fixed. No new questions: the
queries are search_eval.py's (bank paraphrases, NEW questions, NLLB rewordings; tune odd sections, report even).
Section score variants:
  current       base:  max item score + lam * max chunk cosine (params tuned jointly for the answer)
  sec-tuned     same formula, (w, beta, gamma, lam) re-tuned for section@3
  topk          mean of the top-3 item scores instead of the max (+ lam * chunk), tuned for section@3
  chunk-ce      bge-reranker-v2-m3 reads the top N chunks (base cosine, query language text); section score =
                tuned section score + rho_c * best reranker score among that section's chunks (rho_c tuned)
  chunk-ce only section rank by the best reranker chunk score alone
Report: section@3 and app success (bank holds answer: section in 3 AND right answer in the 3 questions; NEW: section
in 3) on the even sections.
"""
import itertools, json, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search_eval as SE  # noqa: E402
import search as SR  # noqa: E402

KINDS = ("in_bank", "in_bank_nllb", "new_sealion", "new_nllb")
N_CHUNKS = 20
G_W, G_B, G_G, G_L = [0.0, 0.3], [0.0, 0.2, 0.5], [0.0, 0.2], [0.0, 0.25, 0.5, 1.0, 2.0]
G_RC = [0.0, 0.1, 0.2, 0.3, 0.5, 1.0, 2.0]


def sec_scores_topk(idx, S, chk, lam, k=3):
    cols = []
    for s in idx.secs:
        m = S[:, idx.isec == s]
        t = -np.sort(-m, 1)[:, :k]
        cols.append(t.mean(1))
    SI = np.stack(cols, 1)
    SP = np.stack([chk[:, idx.csec == s].max(1) if (idx.csec == s).any() else np.full(len(chk), -1.0)
                   for s in idx.secs], 1)
    return SI + lam * SP


def in3(SS, idx, tsec, ks):
    top = np.argsort(-SS[ks], 1)[:, :3]
    return np.array([tsec[k] in idx.secs[t] for k, t in zip(ks, top)])


def main():
    import torch
    from sentence_transformers import CrossEncoder
    rf = json.load(open(os.path.join(SE.D, "results.split-ft-all.json")))
    rb = json.load(open(os.path.join(SE.D, "results.base.json")))
    evb, qa = SE.load_eval("base")
    evf, _ = SE.load_eval("ft-all")
    chunks = {c["chunk_id"]: c for c in SE.rj(SE.CHUNKS)}
    ce = CrossEncoder(SE.RERANKER, cache_folder=SE.OWN_CACHE, device="cuda", max_length=512,
                      model_kwargs={"dtype": torch.float16})
    langs = sys.argv[1].split(",") if len(sys.argv) > 1 else SE.LANGS     # e.g. "km": one process per language
    tag = "" if len(sys.argv) <= 1 else "." + "-".join(langs)
    out, L = {}, []
    for l in langs:
        b, f = evb[l], evf[l]
        idx = b.idx
        ks = np.array([k for k in range(len(b.qs)) if b.kind[k] in KINDS])
        tune = ks[b.half[ks] == "tune"]
        test = ks[b.half[ks] == "test"]
        dense, lex, ans, chk = b.parts()
        # stage 2 fixed: right answer among the 3 questions shown inside the TRUE section (ft-all + item rerank)
        pf = rf[l]["rerank_qa"]["params"]
        Sf = f.S(pf["w"], pf["beta"], pf["gamma"])
        rho = pf.get("rho", 0.0)
        if f.rr is None and rho:
            import pickle
            p = os.path.join(SE.D, "rerank.ft-all.pkl")                 # split mode: in-section rerank scores
            f.rr = pickle.load(open(p, "rb"))[l]["qa"]
        right = np.zeros(len(b.qs), bool)
        for k in ks:
            row = Sf[k].copy()
            o, _, _ = SR.in_section_ranking(row, f.idx, f.tsec[k], f.idx.groups, k=SR.RERANK_K)
            if f.rr and rho:
                for j in o:
                    row[j] += rho * f.rr.get((k, int(j)), 0.0)
            o, _, _ = SR.in_section_ranking(row, f.idx, f.tsec[k], f.idx.groups)
            right[k] = any(f.right(k, j) for j in SR.distinct_top(o, f.idx.groups, 3))
        inbank = np.char.startswith(b.kind.astype(str), "in_bank")

        def success(v3, sub):
            s = np.where(inbank[sub], v3 & right[sub], v3 | right[sub])
            return {kd: float(s[b.kind[sub] == kd].mean()) for kd in KINDS}

        res = {}
        pb = rb[l]["norerank"]["params"]
        SS0 = idx.section_scores(b.S(pb["w"], pb["beta"], pb["gamma"]), chk, pb["lam"])
        res["current"] = (pb, SS0)
        best = (-1, None, None)
        for w, be, g in itertools.product(G_W, G_B, G_G):
            S = idx.item_scores(dense, lex, ans, chk, w, be, g)
            for lam in G_L:
                for agg in ("max", "topk"):
                    SS = idx.section_scores(S, chk, lam) if agg == "max" else sec_scores_topk(idx, S, chk, lam)
                    v = in3(SS, idx, b.tsec, tune).mean()
                    key = "sec-tuned" if agg == "max" else "topk"
                    if v > res.get(key + "_v", -1):
                        res[key + "_v"] = v
                        res[key] = ({"w": w, "beta": be, "gamma": g, "lam": lam}, SS)
        res.pop("sec-tuned_v"), res.pop("topk_v")
        # chunk reranker on the top N chunks by base cosine
        top_c = np.argsort(-chk[ks], 1)[:, :N_CHUNKS]
        pairs = [(int(k), int(c)) for k, row in zip(ks, top_c) for c in row]
        ctext = [chunks[idx.chunk_ids[c]].get(f"text_{l}") or chunks[idx.chunk_ids[c]]["text_en"] for _, c in pairs]
        sc = ce.predict([(b.qs[k][2], t) for (k, _), t in zip(pairs, ctext)], batch_size=128,
                        activation_fn=torch.nn.Sigmoid(), show_progress_bar=False)
        CE = np.zeros((len(b.qs), len(idx.secs)), np.float32)
        spos = {s: i for i, s in enumerate(idx.secs)}
        for (k, c), s in zip(pairs, sc):
            si = spos.get(idx.csec[c])
            if si is not None:
                CE[k, si] = max(CE[k, si], s)
        SE.log(f"{l}: chunk reranker on {len(pairs)} pairs")
        for base_key in ("sec-tuned", "topk"):
            p0, SSt = res[base_key]
            bestv, bestr = -1, 0.0
            for rc in G_RC:
                v = in3(SSt + rc * CE, idx, b.tsec, tune).mean()
                if v > bestv:
                    bestv, bestr = v, rc
            res[f"{base_key} + chunk-ce"] = ({**p0, "rho_c": bestr}, SSt + bestr * CE)
        res["chunk-ce only"] = ({}, CE)
        out[l] = {}
        for name, (p, SS) in res.items():
            v3 = in3(SS, idx, b.tsec, test)
            out[l][name] = {"params": p, "section@3": {kd: float(v3[b.kind[test] == kd].mean()) for kd in KINDS},
                            "success": success(v3, test)}
            SE.log(f"{l} {name}: sec@3 " + " ".join(f"{kd} {out[l][name]['section@3'][kd]:.3f}" for kd in KINDS))
        evb[l] = evf[l] = None
    json.dump(out, open(os.path.join(SE.D, f"section_experiments{tag}.json"), "w"), indent=1)
    L = ["# Hierarchical search: section step experiments", "",
         f"Section stage tuned on its own objective (true section among the 3, odd sections); inside the section fixed "
         f"(ft-all + item rerank). chunk-ce = bge-reranker-v2-m3 on the top {N_CHUNKS} chunks. Even sections.", "",
         "| lang | section variant | params | sec@3 in_bank | sec@3 in_bank_nllb | sec@3 new_sealion | sec@3 new_nllb "
         "| success in_bank | success in_bank_nllb | success new_sealion | success new_nllb |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for l, rows in out.items():
        for n, x in rows.items():
            L.append(f"| {l} | {n} | {json.dumps(x['params'])} | " + " | ".join(f"{x['section@3'][k]:.3f}" for k in KINDS)
                     + " | " + " | ".join(f"{x['success'][k]:.3f}" for k in KINDS) + " |")
    open(os.path.join(SE.D, f"section_experiments{tag}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
