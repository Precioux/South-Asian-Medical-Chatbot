import json, os, sys, numpy as np
sys.path.insert(0, "offline")
import embed_eval as E, embed_eval2 as E2
D = E.D
d = json.load(open(os.path.join(D, "data.json"))); nl = json.load(open(os.path.join(D, "nllb.json")))
qs, neg = E.query_sets(d, nl); items = d["items"]
qa_ids = sorted(items); idx_of = {q: i for i, q in enumerate(qa_ids)}
eq = np.load(os.path.join(D, "answers.BGE-M3.npy")); e2 = json.load(open(os.path.join(D, "eval2.json")))
out = {}
for name in ("BGE-M3", "SEA-LION-Embed-300M"):
    vec = dict(np.load(os.path.join(D, f"vec.{name}.npz")))
    for l in E.LANGS:
        w = e2[name][l]["best_w"]
        ids = sorted({q for q, _ in d["strings"][l]}); col = {q: i for i, q in enumerate(ids)}
        owner = np.array([col[q] for q, _ in d["strings"][l]])
        pos = [k for k, q in enumerate(qs[l]) if q[0] in ("paraphrase", "nllb") and items[q[1]]["pool"]]
        P, Q, N = E2.lexical([t for _, t in d["strings"][l]], [qs[l][k][2] for k in pos], neg[l])
        S = E2.item_max(vec[f"q_{l}"][pos] @ vec[f"pool_{l}"].T + w * (Q @ P.T).toarray().astype(np.float32), owner, len(ids))
        isec = np.array([items[q]["section"] for q in ids]); secs = np.unique(isec)
        # section score = best item score in the section
        SS = np.stack([S[:, isec == s].max(1) for s in secs], 1)
        rank = np.argsort(-SS, axis=1)
        tgt = [qs[l][k][1] for k in pos]; tsec = np.array([items[t]["section"] for t in tgt])
        sec_at = {k: float((secs[rank[:, :k]] == tsec[:, None]).any(1).mean()) for k in (1, 2, 3)}
        # answer within the TRUE section (user confirmed it)
        Sm = np.where(isec[None, :] == tsec[:, None], S, -np.inf)
        top = np.argsort(-Sm, axis=1)[:, :2]
        eqi = eq[[idx_of[q] for q in ids]]; teq = eq[[idx_of[t] for t in tgt]]
        ans = (np.einsum("qkd,qd->qk", eqi[top], teq) >= E2.ANS_EQ) | (np.array(ids)[top] == np.array(tgt)[:, None])
        a1, a2 = float(ans[:, 0].mean()), float(ans.any(1).mean())
        r = {"section@1": sec_at[1], "section@2": sec_at[2], "section@3": sec_at[3], "answer@1|section": a1, "answer@2|section": a2,
             "overall_top3sections_then_answer@1": sec_at[3] * a1, "overall_top3sections_then_answer@2": sec_at[3] * a2}
        out[f"{name}|{l}"] = r
        print(f"{name:20s} {l}: section@1 {sec_at[1]:.3f} @2 {sec_at[2]:.3f} @3 {sec_at[3]:.3f} | answer@1|sec {a1:.3f} @2|sec {a2:.3f} | overall (3 sections shown) @1 {sec_at[3]*a1:.3f} @2 {sec_at[3]*a2:.3f}", flush=True)
json.dump(out, open(os.path.join(D, "hierarchical.json"), "w"), indent=1)
