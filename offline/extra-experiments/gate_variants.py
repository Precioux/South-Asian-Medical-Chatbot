#!/usr/bin/env python
"""Off-topic gate candidates (held-out queries). Every gate is thresholded the same way as the kept one: 2% of the
odd-section in-bank queries rejected (search_eval.tune_gate). The 57 real out-of-scope questions are only a test.

  base_sec    best section score, base BGE-M3          ft_sec    best section score, ft-all
  ft_item     best item score, ft-all                  ft_dense  best plain cosine to a stored wording, ft-all
  base_dense  best plain cosine, base                  rr        best reranker score in ft-all's top section
  clf         logistic classifier on ft-all embeddings (in scope vs synthetic out-of-scope questions)
plus every pair. A pair rejects when either score is low.

Outcome: ft_sec + clf rejects the most real negatives (paediatric 20-36%, off-topic 62-78%) while turning away
1-7% of new in-scope questions. Still the weakest part of the search: paediatric questions overlap with adult care,
and 25 of them make one question worth 4 points.

    <emb python> offline/extra-experiments/gate_variants.py      (after search/evaluate.py)
-> out/offline/search/extra/gate_variants.md
"""
import itertools, os, pickle, sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from offline.common import ALL_LANGS, SEARCH, read_json, write_text
from offline.search import evaluate as E


def main():
    data = E.load_data()
    vec = {m: dict(np.load(os.path.join(SEARCH, f"vec.{m}.npz"))) for m in ("base", "ft-all")}
    params = read_json(os.path.join(SEARCH, "params.json"))
    clf = pickle.load(open(os.path.join(SEARCH, "gate_clf.pkl"), "rb"))
    cache = pickle.load(open(os.path.join(SEARCH, "rerank.pkl"), "rb"))
    groups = [("in_bank", "in-bank"), ("new_sealion", "new"), ("new_nllb", "new NLLB"), ("paediatric", "paediatric"),
              ("off_topic", "off-topic")]
    L = ["# Off-topic gate candidates (share rejected; in-scope kinds on even sections)", ""]
    for l in ALL_LANGS:
        b, f = E.LangData(data, l, vec["base"]), E.LangData(data, l, vec["ft-all"])
        pb, pf = E.tune_inside(b), params[l]["inside"]
        Sb, Sf = b.scores(pb), f.scores(pf)
        SSf = f.idx.section_scores(Sf, f.parts[3], pf["lam"])
        # best reranker score among the top items of ft-all's top section (0 where the pair was never scored)
        rr = np.array([max(cache[l].get((f.texts[k], f.idx.ids[j]), 0.0) for j in f.idx.ranked(Sf[k], f.idx.secs[SSf[k].argmax()])[:5])
                       for k in range(len(f.texts))])
        feats = {"base_sec": b.idx.section_scores(Sb, b.parts[3], pb["lam"]).max(1), "ft_sec": SSf.max(1),
                 "ft_item": Sf.max(1), "ft_dense": f.parts[0].max(1), "base_dense": b.parts[0].max(1), "rr": rr,
                 "clf": clf.decision_function(f.qv)}
        ref = f.tune & np.isin(f.kind, E.KINDS[:2])
        rows = []
        for gate in [(k,) for k in feats] + list(itertools.combinations(feats, 2)):
            thr = E.tune_gate({k: feats[k] for k in gate}, ref)
            rej = np.any([feats[k] <= t for k, t in thr.items()], 0)
            mask = lambda kd: (f.kind == kd) & (f.test | ~np.isin(f.kind, E.KINDS))
            rows.append(("+".join(gate), [rej[mask(kd)].mean() for kd, _ in groups]))
        L += [f"## {l}", "", "| gate | " + " | ".join(n for _, n in groups) + " |", "|---|" + "---|" * len(groups)]
        L += [f"| {g} | " + " | ".join(f"{x:.3f}" for x in r) + " |" for g, r in sorted(rows, key=lambda x: -sum(x[1][3:]))]
        L.append("")
    write_text(os.path.join(SEARCH, "extra", "gate_variants.md"), L)
    print("\n".join(L))


if __name__ == "__main__":
    main()
