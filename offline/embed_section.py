#!/usr/bin/env python
"""Section step of the hierarchical search: rank the 51 sections from the query.  <emb python> offline/embed_section.py
Variants (section score):  items = best item (question strings, hybrid)   passage = best chunk text of the section
mix = items + lambda x passage (lambda on odd sections, reported on even). Reported for queries whose question is in
the bank (reworded) and for NEW questions (held-out items: no twin in the bank), SEA-LION and NLLB wording.
Also: how often the section step can be skipped (top-1 section beats top-2 by a margin) with >= 97% right."""
import json, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import embed_eval as E, embed_eval2 as E2
D = E.D
LAMBDAS = [0.0, 0.25, 0.5, 1.0, 2.0]


def main():
    d = json.load(open(os.path.join(D, "data.json"))); nl = json.load(open(os.path.join(D, "nllb.json")))
    qs, neg = E.query_sets(d, nl); items = d["items"]; e2 = json.load(open(os.path.join(D, "eval2.json")))
    out = {}
    for name in ("BGE-M3", "SEA-LION-Embed-300M"):
        vec = dict(np.load(os.path.join(D, f"vec.{name}.npz")))
        side = dict(np.load(os.path.join(D, f"side.{name}.npz"), allow_pickle=True))
        csec = np.array([int(str(c)[1:3]) for c in side["chunk_ids"]])
        for l in E.LANGS:
            w = e2[name][l]["best_w"]
            ids = sorted({q for q, _ in d["strings"][l]}); col = {q: i for i, q in enumerate(ids)}
            owner = np.array([col[q] for q, _ in d["strings"][l]]); isec = np.array([items[q]["section"] for q in ids])
            secs = np.unique(isec)
            P, Q, N = E2.lexical([t for _, t in d["strings"][l]], [t for _, _, t in qs[l]], neg[l])
            S = E2.item_max(vec[f"q_{l}"] @ vec[f"pool_{l}"].T + w * (Q @ P.T).toarray().astype(np.float32), owner, len(ids))
            SI = np.stack([S[:, isec == s].max(1) for s in secs], 1)
            C = vec[f"q_{l}"] @ side[f"chunk_{l}"].T
            SP = np.stack([C[:, csec == s].max(1) if (csec == s).any() else np.full(len(C), -1.0) for s in secs], 1)
            groups = {"in_bank": [k for k, q in enumerate(qs[l]) if q[0] in ("paraphrase", "nllb") and items[q[1]]["pool"]],
                      "new_sealion": [k for k, q in enumerate(qs[l]) if q[0] == "heldout"],
                      "new_nllb": [k for k, q in enumerate(qs[l]) if q[0] == "nllb" and not items[q[1]]["pool"]]}
            res = {}
            for lam in LAMBDAS:
                M = SI + lam * SP
                rk = np.argsort(-M, axis=1)
                r = {}
                for g, ks in groups.items():
                    ts = np.array([items[qs[l][k][1]]["section"] for k in ks]); rr = rk[ks]
                    tune, test = ts % 2 == 1, ts % 2 == 0
                    hit1, hit3 = secs[rr[:, 0]] == ts, (secs[rr[:, :3]] == ts[:, None]).any(1)
                    r[g] = {h: {"@1": float(hit1[m].mean()), "@3": float(hit3[m].mean())} for h, m in (("tune", tune), ("test", test))}
                    # skip rule: margin between top-1 and top-2 section scores
                    sc = np.sort(M[ks], axis=1)[:, ::-1]; mg = sc[:, 0] - sc[:, 1]
                    best = None
                    for dl in np.round(np.arange(0.0, 0.3, 0.01), 2):
                        sk = (mg >= dl) & tune
                        if sk.sum() and hit1[sk].mean() >= 0.97:
                            best = {"delta": float(dl), "skip_rate_test": float(((mg >= dl) & test).sum() / max(1, test.sum())),
                                    "right_when_skipped_test": float(hit1[(mg >= dl) & test].mean()) if ((mg >= dl) & test).any() else None}
                            break
                    r[g]["skip"] = best
                res[str(lam)] = r
            lam = max(LAMBDAS, key=lambda x: res[str(x)]["new_sealion"]["tune"]["@1"] + res[str(x)]["in_bank"]["tune"]["@1"])
            out[f"{name}|{l}"] = {"lambda": lam, "res": res}
            f = lambda g, x: f"@1 {res[str(x)][g]['test']['@1']:.3f} @3 {res[str(x)][g]['test']['@3']:.3f}"
            print(f"{name:20s} {l} lambda={lam}: in bank {f('in_bank', 0.0)} -> {f('in_bank', lam)} | new {f('new_sealion', 0.0)} -> "
                  f"{f('new_sealion', lam)} | new NLLB {f('new_nllb', 0.0)} -> {f('new_nllb', lam)} | skip(in bank) {res[str(lam)]['in_bank']['skip']}", flush=True)
    json.dump(out, open(os.path.join(D, "section.json"), "w"), indent=0)


if __name__ == "__main__":
    main()
