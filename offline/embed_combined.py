#!/usr/bin/env python
"""Combined search: own-language + English bank (max) and section first (top-3), BGE-M3, saved vectors, CPU.
    <emb python> offline/embed_combined.py   -> out/offline/embed/combined.json
item score    = max(cos(query, own-language strings), cos(query, English strings)), best string per item
section score = best item in the section + lambda x best passage (own-language and English chunk text, max);
                lambda from embed_section (own-language tuning)
answer        = top items inside the right section (the health worker picks it from the top 3).
Queries: in the bank (held-out paraphrase / NLLB wording of a bank item) and NEW (held-out items), km/lo/vi; English
uses its own bank only."""
import json, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import embed_eval as E, embed_eval2 as E2
D = E.D
NAME = "BGE-M3"


def main():
    d = json.load(open(os.path.join(D, "data.json"))); nl = json.load(open(os.path.join(D, "nllb.json")))
    qs, _ = E.query_sets(d, nl); items = d["items"]
    qa_ids = sorted(items); idx_of = {q: i for i, q in enumerate(qa_ids)}
    eq = np.load(os.path.join(D, "answers.BGE-M3.npy"))
    sec_cfg = json.load(open(os.path.join(D, "section.json")))
    vec = dict(np.load(os.path.join(D, f"vec.{NAME}.npz")))
    side = dict(np.load(os.path.join(D, f"side.{NAME}.npz"), allow_pickle=True))
    csec = np.array([int(str(c)[1:3]) for c in side["chunk_ids"]])
    ids = sorted({q for q, _ in d["strings"]["en"]}); col = {q: i for i, q in enumerate(ids)}
    isec = np.array([items[q]["section"] for q in ids]); secs = np.unique(isec)
    eqi = eq[[idx_of[q] for q in ids]]
    out = {}
    for l in E.LANGS:
        lam = sec_cfg[f"{NAME}|{l}"]["lambda"]
        own = np.array([col[q] for q, _ in d["strings"][l]]); eng = np.array([col[q] for q, _ in d["strings"]["en"]])
        groups = {"in_bank": [k for k, q in enumerate(qs[l]) if q[0] in ("paraphrase", "nllb") and items[q[1]]["pool"]],
                  "new": [k for k, q in enumerate(qs[l]) if not items[q[1]]["pool"]]}
        res = {}
        for variant in (("own",) if l == "en" else ("own", "both")):
            for g, ks in groups.items():
                qv = vec[f"q_{l}"][ks]
                S = E2.item_max(qv @ vec[f"pool_{l}"].T, own, len(ids))
                C = qv @ side[f"chunk_{l}"].T
                if variant == "both":
                    S = np.maximum(S, E2.item_max(qv @ vec["pool_en"].T, eng, len(ids)))
                    C = np.maximum(C, qv @ side["chunk_en"].T)
                SP = np.stack([C[:, csec == s].max(1) for s in secs], 1)
                SI = np.stack([S[:, isec == s].max(1) for s in secs], 1)
                rk = np.argsort(-(SI + lam * SP), axis=1)
                tgt = [qs[l][k][1] for k in ks]; tsec = np.array([items[t]["section"] for t in tgt])
                s3 = (secs[rk[:, :3]] == tsec[:, None]).any(1)
                r = {"section@1": float((secs[rk[:, 0]] == tsec).mean()), "section@3": float(s3.mean())}
                if g == "in_bank":
                    teq = eq[[idx_of[t] for t in tgt]]
                    Sm = np.where(isec[None, :] == tsec[:, None], S, -np.inf)
                    top = np.argsort(-Sm, axis=1)[:, :2]
                    ok = (np.einsum("qkd,qd->qk", eqi[top], teq) >= E2.ANS_EQ) | (np.array(ids)[top] == np.array(tgt)[:, None])
                    flat = np.argsort(-S, axis=1)[:, :2]
                    okf = (np.einsum("qkd,qd->qk", eqi[flat], teq) >= E2.ANS_EQ) | (np.array(ids)[flat] == np.array(tgt)[:, None])
                    r.update({"flat_answer@1": float(okf[:, 0].mean()), "flat_answer@2": float(okf.any(1).mean()),
                              "answer@1|section": float(ok[:, 0].mean()), "answer@2|section": float(ok.any(1).mean()),
                              "overall@1": float((s3 & ok[:, 0]).mean()), "overall@2": float((s3 & ok.any(1)).mean())})
                res[f"{variant}|{g}"] = r
            a, n = res[f"{variant}|in_bank"], res[f"{variant}|new"]
            print(f"{l} {variant:4s}: in bank: flat @1 {a['flat_answer@1']:.3f} @2 {a['flat_answer@2']:.3f} | section@3 "
                  f"{a['section@3']:.3f} -> overall @1 {a['overall@1']:.3f} @2 {a['overall@2']:.3f} | new: section@1 "
                  f"{n['section@1']:.3f} @3 {n['section@3']:.3f}", flush=True)
        out[l] = res
    json.dump(out, open(os.path.join(D, "combined.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
