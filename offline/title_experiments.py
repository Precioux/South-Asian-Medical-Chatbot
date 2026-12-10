#!/usr/bin/env python
"""Section titles as a section signal (2026-12-10). Until now the section score used only content (stored questions +
chunks), never the titles. Cost on the phone: 51 dot products per query.
    <emb python> offline/title_experiments.py   -> out/offline/search/title_experiments.md / .json

SS = section-tuned score (section_experiments.<lang>.json "sec-tuned") + tau * title score,
title score = max(cos(q, title in the query language), cos(q, English title)) with base BGE-M3
(km/lo queries often keep English terms). tau tuned on odd sections (section@3), reported on even sections; then the
expert set (shown questions + grades from retrieved.v2.json / judged.json / combined.json; 3 shown answers count
together) as the final check.
"""
import json, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search_eval as SE  # noqa: E402
from validate_expert import build_index  # noqa: E402
import search as SR  # noqa: E402

KINDS = ("in_bank", "in_bank_nllb", "new_sealion", "new_nllb")
TAUS = [0.0, 0.1, 0.2, 0.3, 0.5, 0.75, 1.0, 1.5]
ROOT = SE.ROOT
VAL = os.path.join(ROOT, "out", "offline", "validation")


def in3(SS, secs, tsec, ks):
    top = np.argsort(-SS[ks], 1)[:, :3]
    return np.array([tsec[k] in secs[t] for k, t in zip(ks, top)])


def main():
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer("BAAI/bge-m3", cache_folder=SE.MAHDI_CACHE, device="cuda")
    enc = lambda t: m.encode(t, batch_size=64, normalize_embeddings=True, convert_to_numpy=True).astype(np.float32)  # noqa: E731
    chunks = SE.rj(SE.CHUNKS)
    title = {c["section_number"]: c["section_title"] for c in chunks}
    tr = json.load(open(os.path.join(ROOT, "out", "offline", "translate", "titles.json"), encoding="utf-8"))
    evb, _ = SE.load_eval("base")
    out, L = {}, ["# Section titles as a section signal", "",
                  "SS = section-tuned score + tau * max(cos(q, title in query language), cos(q, English title)). tau "
                  "tuned on odd sections (section@3); even sections reported.", "",
                  "| lang | tau | sec@3 in_bank | in_bank_nllb | new_sealion | new_nllb | (tau = 0: same order) |",
                  "|---|---|---|---|---|---|---|"]
    taus = {}
    for l in SE.LANGS:
        b = evb[l]
        idx = b.idx
        p = json.load(open(os.path.join(SE.D, f"section_experiments.{l}.json")))[l]["sec-tuned"]["params"]
        dense, lex, ans, chk = b.parts()
        SS = idx.section_scores(idx.item_scores(dense, lex, ans, chk, p["w"], p["beta"], p["gamma"]), chk, p["lam"])
        tv_en = enc([title[s] for s in idx.secs])
        tv_l = enc([tr[l].get(title[s], title[s]) for s in idx.secs]) if l != "en" else tv_en
        T = np.maximum(b.qv @ tv_l.T, b.qv @ tv_en.T)
        ks = np.array([k for k in range(len(b.qs)) if b.kind[k] in KINDS])
        tune, test = ks[b.half[ks] == "tune"], ks[b.half[ks] == "test"]
        best = max(TAUS, key=lambda t: (in3(SS + t * T, idx.secs, b.tsec, tune).mean(), -t))
        taus[l] = best
        res = {}
        for t in (0.0, best):
            v = in3(SS + t * T, idx.secs, b.tsec, test)
            res[t] = {kd: float(v[b.kind[test] == kd].mean()) for kd in KINDS}
        out[l] = {"tau": best, "sec3_tau0": res[0.0], "sec3_best": res[best]}
        L.append(f"| {l} | {best} | " + " | ".join(f"{res[0.0][k]:.3f} → {res[best][k]:.3f}" for k in KINDS) + " | |")
        SE.log(f"{l}: tau {best} " + " ".join(f"{k} {res[0.0][k]:.3f}->{res[best][k]:.3f}" for k in KINDS))
        evb[l] = None
    # expert final check
    R = json.load(open(os.path.join(VAL, "retrieved.v2.json")))
    V = {(x["id"], x["answer"]): x["verdict"] for x in json.load(open(os.path.join(VAL, "judged.json")))["pairs"]}
    C = {(x["id"], tuple(x["answers"])): x["verdict"] for x in json.load(open(os.path.join(VAL, "combined.json")))["sets"]}
    bank = [json.loads(x) for x in open(os.path.join(ROOT, R["bank"]), encoding="utf-8")]
    ab = {r["answer"]["en"] for r in bank}
    cov = {i for (i, a), v in V.items() if v == "full" and a in ab}
    res = R["results"]
    eqg = SR.answer_groups(enc([r["answer"]["en"] for r in bank]))
    t3 = {"sec-tuned": {}, "sec-tuned + title": {}}
    for l in SE.LANGS:
        qi = [i for i, q in enumerate(res) if q["lang"] == l]
        idx, _ = build_index(m, bank, chunks, l, eqg)
        p = json.load(open(os.path.join(SE.D, f"section_experiments.{l}.json")))[l]["sec-tuned"]["params"]
        texts = [res[i]["text"] for i in qi]
        qv = enc(texts)
        dense, lex, ans, chk = idx.parts(qv, texts)
        SS = idx.section_scores(idx.item_scores(dense, lex, ans, chk, p["w"], p["beta"], p["gamma"]), chk, p["lam"])
        tv_en = enc([title[s] for s in idx.secs])
        tv_l = enc([tr[l].get(title[s], title[s]) for s in idx.secs]) if l != "en" else tv_en
        T = np.maximum(qv @ tv_l.T, qv @ tv_en.T)
        for name, S2 in (("sec-tuned", SS), ("sec-tuned + title", SS + taus[l] * T)):
            for row, i in zip(S2, qi):
                t3[name][i] = [int(s) for s in idx.secs[np.argsort(-row)[:3]]]
    G = [("original EN", lambda q: q["kind"] == "original"), ("expert KM", lambda q: q["kind"] == "original_expert_km"),
         ("EN rewordings", lambda q: q["lang"] == "en" and q["kind"].startswith("reword")),
         ("SEA-LION km/lo/vi", lambda q: q["kind"].endswith("_sealion")), ("all", lambda q: True)]
    L += ["", "## Expert set (success; 3 shown answers count together)", "",
          "| section step | " + " | ".join(g for g, _ in G) + " | failures on originals |", "|---|" + "---|" * (len(G) + 1)]
    for name, tt in t3.items():
        cells, fails = [], []
        for g, f in G:
            ii = [i for i, q in enumerate(res) if f(q)]
            ok = 0
            for i in ii:
                r = res[i]
                good = r["true_section"] in tt[i] and (
                    any(V.get((r["id"], s["answer"])) == "full" for s in r["shown"])
                    or C.get((r["id"], tuple(s["answer"] for s in r["shown"]))) == "full" or r["id"] not in cov)
                ok += good
                if g in ("original EN", "expert KM") and not good:
                    fails.append(f"{g[:2]}:Q{r['id']}")
            cells.append(f"{ok}/{len(ii)}")
        L.append(f"| {name} | " + " | ".join(cells) + f" | {' '.join(fails)} |")
    json.dump(out, open(os.path.join(SE.D, "title_experiments.json"), "w"), indent=1)
    open(os.path.join(SE.D, "title_experiments.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
