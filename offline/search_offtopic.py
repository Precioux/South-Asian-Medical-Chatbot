#!/usr/bin/env python
"""Off-topic gate for the offline search: which score best separates questions this guideline does not cover?
    <emb python> offline/search_offtopic.py          (after search_eval.py: base, ft-all, rerank.ft-all.pkl)
                                                     -> out/offline/search/offtopic.json, offtopic.md

Candidate gate scores, per query (higher = more in scope):
  base_sec   best section score, base BGE-M3 (the gate used so far, = split mode)
  ft_sec     best section score, BGE-M3 fine-tuned on the bank (ft-all)
  ft_item    best item score (ft-all, hybrid)
  ft_dense   best plain cosine to any stored question (ft-all)
  base_dense best plain cosine to any stored question (base)
  rr         best cross-encoder score (question + answer) among the top 5 items of ft-all's top section
  clf        logistic regression on the ft-all query embedding: in scope = the bank's stored wordings (held-out
             paraphrases and NEW items excluded) + the guideline passages, all 4 languages; out of scope = synthetic
             questions from offline/gen_offtopic.py (SEA-LION, never shown the 57 real negatives), 4 languages.
Combinations reject a query when ANY of their scores is low: every score is turned into its percentile among the
tune-half in-bank questions and the minimum is taken.
Threshold: the same rule for every gate, set ONLY from in-scope questions: at most 2% of the tune-half (odd sections)
in-bank questions (SEA-LION + NLLB wordings) are rejected. The 57 negatives (25 expert paediatric questions from
other MOH guidelines, 32 off-topic / unsafe) are never used to tune; they are the test, with the even-section
in-bank and NEW questions (NEW = in the guideline but not in the bank: rejecting them is a mistake too, they
should get the section page).
"""
import itertools, json, os, pickle, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search as SR  # noqa: E402
import search_eval as SE  # noqa: E402

D = SE.D
OFF_POS_MAX = 0.02


def features(l, evb, evf, rb, rf, rr):
    b, f = evb[l], evf[l]
    pb, pf = rb[l]["norerank"]["params"], rf[l]["norerank"]["params"]
    Sb = b.S(pb["w"], pb["beta"], pb["gamma"])
    SSb = b.idx.section_scores(Sb, b.parts()[3], pb["lam"])
    Sf = f.S(pf["w"], pf["beta"], pf["gamma"])
    SSf = f.idx.section_scores(Sf, f.parts()[3], pf["lam"])
    top_f = f.idx.secs[SSf.argmax(1)]
    rrq = rr[l]["qa"]
    rr_best = np.array([max(rrq.get((k, int(j)), 0.0) for j in
                            SR.in_section_ranking(Sf[k], f.idx, top_f[k], f.idx.groups, k=SR.RERANK_K)[0])
                        for k in range(len(Sf))])
    return {"base_sec": SSb.max(1), "ft_sec": SSf.max(1), "ft_item": Sf.max(1), "ft_dense": f.parts()[0].max(1),
            "base_dense": b.parts()[0].max(1), "rr": rr_best}


def train_classifier():
    """-> (fitted LogisticRegression, held-out synthetic accuracy) or None if offtopic_gen.jsonl is missing."""
    p = os.path.join(D, "offtopic_gen.jsonl")
    if not os.path.exists(p):
        return None
    from sklearn.linear_model import LogisticRegression
    gen = [json.loads(l) for l in open(p, encoding="utf-8")]
    cache = os.path.join(D, "offtopic_gen.ft-all.npy")
    texts = [x[l] for x in gen for l in SE.LANGS if x.get(l)]
    gid = np.array([i for i, x in enumerate(gen) for l in SE.LANGS if x.get(l)])
    if os.path.exists(cache):
        G = np.load(cache)
    else:
        G = SE.enc(SE.load_st("ft-all"), texts)
        np.save(cache, G)
    vec = np.load(os.path.join(D, "vec.ft-all.npz"))
    pos = np.vstack([vec[f"pool_{l}"] for l in SE.LANGS] + [vec[f"chunk_{l}"] for l in SE.LANGS])
    rnd = np.random.default_rng(0)
    test_g = rnd.random(len(gen)) < 0.2                       # 20% of the synthetic questions held out (all languages)
    Xn, Xn_test = G[~test_g[gid]], G[test_g[gid]]
    X = np.vstack([pos, Xn])
    y = np.r_[np.ones(len(pos)), np.zeros(len(Xn))]
    clf = LogisticRegression(C=1.0, class_weight="balanced", max_iter=2000).fit(X, y)
    acc = float((clf.predict(Xn_test) == 0).mean())
    print(f"classifier: {len(pos)} in-scope, {len(Xn)} synthetic out-of-scope; held-out synthetic rejected {acc:.3f}",
          flush=True)
    return clf, acc


def main():
    rb, rf = json.load(open(os.path.join(D, "results.base.json"))), json.load(open(os.path.join(D, "results.ft-all.json")))
    rr = pickle.load(open(os.path.join(D, "rerank.ft-all.pkl"), "rb"))
    evb, _ = SE.load_eval("base")
    evf, _ = SE.load_eval("ft-all")
    sp = SE.lj("split.json")
    n_expert = 25                                            # split.json negatives: 25 expert sheet, then 32 extra
    out, lines = {}, ["# Off-topic gate", "", __doc__.split("\n", 2)[2].strip(), ""]
    tc = train_classifier()
    if tc:
        lines += [f"Classifier: held-out synthetic out-of-scope questions rejected (default 0.5 cut): {tc[1]:.3f}", ""]
    for l in SE.LANGS:
        F = features(l, evb, evf, rb, rf, rr)
        if tc:
            F["clf"] = tc[0].decision_function(evf[l].qv)
        ev = evf[l]
        kind, half = ev.kind, ev.half
        tune = np.isin(kind, ["in_bank", "in_bank_nllb"]) & (half == "tune")
        # percentile of each score among the tune in-bank questions
        P = {k: np.searchsorted(np.sort(v[tune]), v) / tune.sum() for k, v in F.items()}
        neg_idx = np.where(kind == "negative")[0]
        groups = {"in_bank": (kind == "in_bank") & (half == "test"), "in_bank_nllb": (kind == "in_bank_nllb") & (half == "test"),
                  "new_sealion": (kind == "new_sealion") & (half == "test"), "new_nllb": (kind == "new_nllb") & (half == "test"),
                  "neg_expert": np.isin(np.arange(len(kind)), neg_idx[:n_expert]),
                  "neg_offtopic": np.isin(np.arange(len(kind)), neg_idx[n_expert:])}
        res = {}
        names = list(F)
        gates = [(n,) for n in names] + [c for c in itertools.combinations(names, 2)] + [("base_sec", "ft_sec", "rr")]
        if "clf" in F:
            gates += [("clf", "ft_sec", "rr")]
        for g in gates:
            m = np.min(np.stack([P[k] for k in g]), 0)
            thr = np.quantile(m[tune], OFF_POS_MAX)
            rej = m < thr
            res["+".join(g)] = {k: float(rej[v].mean()) for k, v in groups.items()}
        out[l] = res
        lines += [f"## {l}", "", "| gate | in-bank rejected | in-bank NLLB | NEW rejected | NEW NLLB | expert (paediatric) "
                  "rejected | off-topic rejected |", "|---|---|---|---|---|---|---|"]
        for g, r in sorted(res.items(), key=lambda x: -(x[1]["neg_expert"] + x[1]["neg_offtopic"])):
            lines.append(f"| {g} | {r['in_bank']:.3f} | {r['in_bank_nllb']:.3f} | {r['new_sealion']:.3f} | {r['new_nllb']:.3f} | "
                         f"{r['neg_expert']:.2f} | {r['neg_offtopic']:.2f} |")
        lines.append("")
        print(f"{l}: " + " | ".join(f"{g} exp {r['neg_expert']:.2f} off {r['neg_offtopic']:.2f} new {r['new_sealion']:.3f}"
                                     for g, r in sorted(res.items(), key=lambda x: -(x[1]['neg_expert'] + x[1]['neg_offtopic']))[:6]),
              flush=True)
        evb[l] = evf[l] = None
    json.dump(out, open(os.path.join(D, "offtopic.json"), "w"), indent=1)
    open(os.path.join(D, "offtopic.md"), "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
