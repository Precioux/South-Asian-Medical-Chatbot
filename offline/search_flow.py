#!/usr/bin/env python
"""Final offline answer flow: suggestion-only, simulated end to end on the leakage-free split.
    <emb python> offline/search_flow.py [--gate ft_sec]     -> out/offline/search/flow.json, flow.md

Flow (one language's bank; BGE-M3 base for the section step, BGE-M3 fine-tuned on the bank (ft-all) inside the section,
bge-reranker-v2-m3 on the top 5; all weights / thresholds from the odd sections, results on the even sections):
 0. off-topic gate (offline/search_offtopic.py): score below the 2% quantile of in-bank questions -> "This guideline
    does not cover your question" (+ the section list to browse).
 1. section: base top-1 section beats top-2 by >= delta_s -> taken; otherwise the health worker picks among the top 3
    section titles or "None of these" -> not covered.
 2. inside the section: NEVER a single direct answer. The top 2-3 stored questions with DIFFERENT answers are shown,
    followed by "None of these" -> the section page marked "not covered in the question bank". The answer (with the
    citation and the guideline excerpt) is shown only after the health worker picks a question.
Number of suggestions: 2, 3, or adaptive (3rd shown only when its score is within DELTA3 of the top one).

Why suggestion-only (no direct answer): offline/search_eval.py looked for a score threshold above which the top item
could be shown directly with <= 5% wrong answers. On the test half almost no query qualifies (0-2% of in-bank
rewordings) once questions with no stored twin are part of the traffic: a confident score does not mean a right
answer, because the bank holds many siblings that differ in one qualifier (risk level, adult/child, phase of care).
Showing the question that was matched lets the health worker see WHAT is being answered before reading a dose or
threshold; a wrong match becomes visible instead of silent. The right answer is among 2-3 suggestions far more often
(about 9 in 10 in-bank questions) than it is at rank 1, and "None of these" always leads to the section page, so a
miss ends at the guideline text, not at a wrong answer.
"""
import argparse, json, os, pickle, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search as SR  # noqa: E402
import search_eval as SE  # noqa: E402
import search_offtopic as SO  # noqa: E402

D = SE.D
OFF_POS_MAX, SEC_AUTO_MIN = 0.02, 0.97
DELTAS3 = [0.0, 0.02, 0.05, 0.08, 0.12, 0.2, 9.0]
KINDS = ("in_bank", "in_bank_nllb", "new_sealion", "new_nllb")


def run_lang(l, evb, evf, rb, rf, rs, rr, gate, clf):
    b, f = evb[l], evf[l]
    pb, pf = rb[l]["norerank"]["params"], rf[l]["norerank"]["params"]
    rho = rs[l]["rerank_qa"]["params"]["rho"]
    F = SO.features(l, evb, evf, rb, rf, rr)
    if clf is not None:
        F["clf"] = clf.decision_function(f.qv)
    SSb = b.idx.section_scores(b.S(pb["w"], pb["beta"], pb["gamma"]), b.parts()[3], pb["lam"])
    Sf = f.S(pf["w"], pf["beta"], pf["gamma"])
    kind, half, tsec, idx = f.kind, f.half, f.tsec, f.idx
    tune = np.isin(kind, ["in_bank", "in_bank_nllb"]) & (half == "tune")
    # 0. gate: min percentile over the gate's scores, cut at the 2% quantile of tune in-bank questions
    P = np.min(np.stack([np.searchsorted(np.sort(F[g][tune]), F[g]) / tune.sum() for g in gate]), 0)
    off = P < np.quantile(P[tune], OFF_POS_MAX)
    # 1. section
    rank = np.argsort(-SSb, axis=1)
    srt = np.take_along_axis(SSb, rank[:, :2], 1)
    top_sec, margin = idx.secs[rank[:, 0]], srt[:, 0] - srt[:, 1]
    in3 = (idx.secs[rank[:, :3]] == tsec[:, None]).any(1)
    delta_s = next((float(d) for d in np.round(np.arange(0, 0.4, 0.01), 2)
                    if ((margin >= d) & tune).any() and (top_sec[(margin >= d) & tune] == tsec[(margin >= d) & tune]).mean()
                    >= SEC_AUTO_MIN), 9.0)
    auto = margin >= delta_s
    chosen = np.where(off, -2, np.where(auto, top_sec, np.where(in3, tsec, -1)))
    # 2. suggestions inside the chosen section
    n = len(Sf)
    hit = np.zeros((n, 3), bool)                     # right answer at suggestion position 1..3
    gap3 = np.full(n, 9.0)                           # score(top-1) - score(3rd suggestion)
    s1, mg = np.full(n, -9.0), np.full(n, -9.0)       # top score, margin to the next different answer (direct-answer test)
    for k in range(n):
        if chosen[k] < 0:
            continue
        row = Sf[k].copy()
        o, _, _ = SR.in_section_ranking(row, idx, chosen[k], idx.groups, k=SR.RERANK_K)
        for j in o:
            row[j] += rho * f.rr.get((k, int(j)), 0.0) if f.rr is not None else 0.0
        o, _, _ = SR.in_section_ranking(row, idx, chosen[k], idx.groups)
        top = SR.distinct_top(o, idx.groups, 3)
        for p, j in enumerate(top):
            hit[k, p] = f.right(k, j)
        if len(top) == 3:
            gap3[k] = row[top[0]] - row[top[2]]
        s1[k] = row[top[0]]
        mg[k] = row[top[0]] - row[top[1]] if len(top) > 1 else 9.0
    sug = chosen >= 0
    # adaptive: smallest DELTA3 whose tune hit rate is within 0.5 point of always-3
    t_in = np.isin(kind, KINDS[:2]) & (half == "tune") & sug
    h3 = hit[t_in].any(1).mean()
    delta3 = next(d for d in DELTAS3 if (hit[t_in, :2].any(1) | (hit[t_in, 2] & (gap3[t_in] <= d))).mean() >= h3 - 0.005)
    rules = {"2": np.full(n, 2), "3": np.full(n, 3), "adaptive": np.where(gap3 <= delta3, 3, 2)}
    curve = [{"delta3": d, "tune_hit": float((hit[t_in, :2].any(1) | (hit[t_in, 2] & (gap3[t_in] <= d))).mean()),
              "tune_mean_shown": float(np.where(gap3[t_in] <= d, 3, 2).mean())} for d in DELTAS3]
    res = {"params": {"gate": "+".join(gate), "delta_s": delta_s, "rho": rho, "delta3": delta3}, "adaptive_curve": curve}
    np.savez(os.path.join(D, f"flow_queries.{l}.npz"), kind=kind, half=half, chosen=chosen, tsec=tsec, s1=s1, mg=mg,
             hit=hit, off=off)
    for rname, ns in rules.items():
        shown_hit = np.array([hit[k, :ns[k]].any() for k in range(n)])
        out = {}
        for kd in KINDS + ("negative",):
            m = (kind == kd) & ((half == "test") | (kd == "negative"))
            nn = max(1, m.sum())
            out[kd] = {"n": int(m.sum()),
                       "rejected_off_topic": float((m & off).sum() / nn),
                       "section_auto": float((m & sug & auto).sum() / nn),
                       "section_asked": float((m & sug & ~auto).sum() / nn),
                       "section_not_shown": float((m & (chosen == -1)).sum() / nn),
                       "right_in_suggestions": float((m & sug & shown_hit).sum() / nn),
                       "right_at_1": float((m & sug & hit[:, 0]).sum() / nn),
                       "none_of_these_right_section_page": float((m & sug & ~shown_hit & (chosen == tsec)).sum() / nn),
                       "none_of_these_wrong_section_page": float((m & sug & ~shown_hit & (chosen != tsec)).sum() / nn),
                       "mean_suggestions": float(ns[m & sug].mean()) if (m & sug).any() else 0.0}
        res[rname] = out
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gate", default="ft_sec", help="'+'-joined gate scores (offline/search_offtopic.py)")
    a = ap.parse_args()
    gate = a.gate.split("+")
    rb, rf = json.load(open(os.path.join(D, "results.base.json"))), json.load(open(os.path.join(D, "results.ft-all.json")))
    rs = json.load(open(os.path.join(D, "results.split-ft-all.json")))
    rr = pickle.load(open(os.path.join(D, "rerank.ft-all.pkl"), "rb"))
    clf = SO.train_classifier()[0] if "clf" in gate else None
    evb, _ = SE.load_eval("base")
    evf, _ = SE.load_eval("ft-all")
    out = {}
    lines = ["# Offline answer flow (suggestion-only)", "", __doc__.split("\n", 2)[2].strip(), "",
             "Even-section test half; negatives = the 57 real out-of-scope questions. Shares of all queries of that kind.", ""]
    for l in SE.LANGS:
        evf[l].rr = rr[l]["qa"]
        out[l] = run_lang(l, evb, evf, rb, rf, rs, rr, gate, clf)
        evb[l] = evf[l] = None
        p = out[l]["params"]
        lines += [f"## {l}  (gate {p['gate']}, delta_s {p['delta_s']}, rho {p['rho']}, adaptive: 3rd shown when within "
                  f"{p['delta3']} of the top)", "",
                  "| kind | suggestions | rejected off-topic | section not in top 3 | right in suggestions | right at #1 | "
                  "None -> right section page | None -> wrong section page | mean shown |", "|---|---|---|---|---|---|---|---|---|"]
        for kd in KINDS + ("negative",):
            for rname in ("2", "3", "adaptive"):
                x = out[l][rname][kd]
                lines.append(f"| {kd} (n={x['n']}) | {rname} | {x['rejected_off_topic']:.3f} | {x['section_not_shown']:.3f} | "
                             f"{x['right_in_suggestions']:.3f} | {x['right_at_1']:.3f} | {x['none_of_these_right_section_page']:.3f} | "
                             f"{x['none_of_these_wrong_section_page']:.3f} | {x['mean_suggestions']:.2f} |")
        lines += ["", "Adaptive rule on the tune half (in-bank): " + ", ".join(
            f"delta {c['delta3']}: right {c['tune_hit']:.3f} with {c['tune_mean_shown']:.2f} shown" for c in out[l]["adaptive_curve"]), ""]
        x = out[l]
        print(f"{l} {p}: " + " | ".join(f"{r}: in-bank right {x[r]['in_bank']['right_in_suggestions']:.3f} (mean "
                                         f"{x[r]['in_bank']['mean_suggestions']:.2f})" for r in ("2", "3", "adaptive"))
              + f" | neg rejected {x['2']['negative']['rejected_off_topic']:.2f}", flush=True)
    json.dump(out, open(os.path.join(D, "flow.json"), "w"), indent=1)
    open(os.path.join(D, "flow.md"), "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
