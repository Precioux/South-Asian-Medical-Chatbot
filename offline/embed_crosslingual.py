#!/usr/bin/env python
"""Same-language vs cross-lingual matching (saved vectors, dense only, CPU).  <emb python> offline/embed_crosslingual.py
A km/lo/vi query (held-out paraphrase or NLLB wording of a bank item) is matched against the bank in its own language
(the design) or against the English bank (no translated questions needed), or against both (max over the two).
Right answer @1/@2 as in embed_eval2 (item, or an item with an equivalent English answer)."""
import json, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import embed_eval as E, embed_eval2 as E2
D = E.D


def main():
    d = json.load(open(os.path.join(D, "data.json"))); nl = json.load(open(os.path.join(D, "nllb.json")))
    qs, _ = E.query_sets(d, nl); items = d["items"]
    qa_ids = sorted(items); idx_of = {q: i for i, q in enumerate(qa_ids)}
    eq = np.load(os.path.join(D, "answers.BGE-M3.npy"))
    out = {}
    for name in ("BGE-M3", "SEA-LION-Embed-300M", "mE5-small"):
        vec = dict(np.load(os.path.join(D, f"vec.{name}.npz")))
        ids_en = sorted({q for q, _ in d["strings"]["en"]})
        for l in ("km", "lo", "vi"):
            ids = sorted({q for q, _ in d["strings"][l]}); assert ids == ids_en
            col = {q: i for i, q in enumerate(ids)}
            own = np.array([col[q] for q, _ in d["strings"][l]]); eng = np.array([col[q] for q, _ in d["strings"]["en"]])
            pos = [k for k, q in enumerate(qs[l]) if q[0] in ("paraphrase", "nllb") and items[q[1]]["pool"]]
            qv = vec[f"q_{l}"][pos]
            S_own = E2.item_max(qv @ vec[f"pool_{l}"].T, own, len(ids))
            S_en = E2.item_max(qv @ vec["pool_en"].T, eng, len(ids))
            tgt = [qs[l][k][1] for k in pos]; teq = eq[[idx_of[t] for t in tgt]]; eqi = eq[[idx_of[q] for q in ids]]
            row = {}
            for nm, S in (("own language", S_own), ("English bank", S_en), ("both", np.maximum(S_own, S_en))):
                top = np.argsort(-S, axis=1)[:, :2]
                ok = (np.einsum("qkd,qd->qk", eqi[top], teq) >= E2.ANS_EQ) | (np.array(ids)[top] == np.array(tgt)[:, None])
                row[nm] = {"answer@1": float(ok[:, 0].mean()), "answer@2": float(ok.any(1).mean())}
            out[f"{name}|{l}"] = row
            print(f"{name:20s} {l}: " + " | ".join(f"{k}: @1 {v['answer@1']:.3f} @2 {v['answer@2']:.3f}" for k, v in row.items()), flush=True)
    json.dump(out, open(os.path.join(D, "crosslingual.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
