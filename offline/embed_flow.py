#!/usr/bin/env python
"""End-to-end simulation of the offline answer flow (BGE-M3, saved vectors, CPU).  <emb python> offline/embed_flow.py

Flow per query (all thresholds per language, tuned on odd sections, reported on even sections):
 0. Off-topic: best section score < tau_off  -> "this guideline does not cover the question"
 1. Section: section score = best item (hybrid + answer + chunk terms, eval4 weights) + lambda x best passage
    (embed_section lambda). Top-1 section beats top-2 by >= delta_s -> taken automatically; otherwise the health worker
    sees the top 3 section titles and picks one (simulated: picks the right one if shown, else "none of these" ->
    "not covered").
 2. Answer, only among the chosen section's items:
      clear match: top1 >= t and margin to the best item with a different answer >= delta  -> stored answer
      close call:  top1 >= t_dym                                                            -> top 2 questions
      otherwise                                                           -> the section's full page, marked
                                                                             "not covered in the question bank"
The suggestion list always ends with "None of these" -> the section's page, so a list without the right question
is not harmful; only a wrong DIRECT answer is. The direct-answer thresholds are therefore tuned on a mix of in-bank and
NEW questions (share P_NEW, both wordings): wrong direct answers <= WRONG_MAX over the mix. P_NEW is unknown for
real users: 0.5 (main) and 0.2 (sensitivity) are reported.
Outcomes are counted for: in-bank rewordings, NEW questions (held-out items: right answer = an equivalent item if the
bank has one, else the right section's page is the best outcome) in SEA-LION and NLLB wording, and the negatives.
"""
import json, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import embed_eval as E  # noqa: E402
import embed_eval2 as E2  # noqa: E402

D = E.D
NAME = "BGE-M3"
WRONG_MAX = 0.05            # wrong stored answers among direct answers
DYM_MIN = 0.70              # right answer among the 2 suggestions, when suggestions are shown
OFF_POS_MAX = 0.02          # in-bank questions wrongly sent to "not covered" at step 0


P_NEWS = (0.5, 0.2)


def main():
    d = json.load(open(os.path.join(D, "data.json"))); nl = json.load(open(os.path.join(D, "nllb.json")))
    qs, neg = E.query_sets(d, nl); items = d["items"]
    qa_ids = sorted(items); idx_of = {q: i for i, q in enumerate(qa_ids)}
    eq = np.load(os.path.join(D, "answers.BGE-M3.npy"))
    e4 = json.load(open(os.path.join(D, "eval4.json")))[NAME]
    sec_cfg = json.load(open(os.path.join(D, "section.json")))
    vec = dict(np.load(os.path.join(D, f"vec.{NAME}.npz")))
    side = dict(np.load(os.path.join(D, f"side.{NAME}.npz"), allow_pickle=True))
    cidx = {str(c): i for i, c in enumerate(side["chunk_ids"])}
    csec = np.array([int(str(c)[1:3]) for c in side["chunk_ids"]])
    out = {}
    for l in E.LANGS:
        w, b, g = map(float, e4[l]["best"].split("|"))
        lam = sec_cfg[f"{NAME}|{l}"]["lambda"]
        ids = sorted({q for q, _ in d["strings"][l]}); col = {q: i for i, q in enumerate(ids)}
        owner = np.array([col[q] for q, _ in d["strings"][l]])
        isec = np.array([items[q]["section"] for q in ids]); secs = np.unique(isec)
        A = side[f"ans_{l}"][[idx_of[q] for q in ids]]; C = side[f"chunk_{l}"][[cidx[items[q]["chunk"]] for q in ids]]
        P, Q, N = E2.lexical([t for _, t in d["strings"][l]], [t for _, _, t in qs[l]], neg[l])
        allq = np.vstack([vec[f"q_{l}"], vec[f"neg_{l}"]])
        lexm = np.vstack([(Q @ P.T).toarray(), (N @ P.T).toarray()]).astype(np.float32)
        S = E2.item_max(allq @ vec[f"pool_{l}"].T + w * lexm, owner, len(ids)) + b * (allq @ A.T) + g * (allq @ C.T)
        CH = allq @ side[f"chunk_{l}"].T
        SP = np.stack([CH[:, csec == s].max(1) for s in secs], 1)
        SI = np.stack([S[:, isec == s].max(1) for s in secs], 1)
        SS = SI + lam * SP
        nq = len(qs[l])
        kind = []
        for k, q in enumerate(qs[l]):
            pool = items[q[1]]["pool"]
            kind.append("in_bank" if q[0] in ("paraphrase", "nllb") and pool else
                        "new_sealion" if q[0] == "heldout" else "new_nllb" if q[0] == "nllb" else "other")
        kind += ["negative"] * len(neg[l])
        kind = np.array(kind)
        tsec = np.array([items[q[1]]["section"] for q in qs[l]] + [-1] * len(neg[l]))
        half = np.where(tsec % 2 == 1, "tune", np.where(tsec >= 0, "test", "neg"))
        eqi = eq[[idx_of[q] for q in ids]]
        tgt_eq = np.vstack([eq[[idx_of[q[1]] for q in qs[l]]], np.zeros((len(neg[l]), eq.shape[1]), np.float32)])
        # does the bank hold an item with an equivalent answer for this query? (new questions: maybe)
        rank = np.argsort(-SS, axis=1)
        top_sec = secs[rank[:, 0]]
        srt = np.sort(SS, axis=1)[:, ::-1]
        sec_best, sec_margin = srt[:, 0], srt[:, 0] - srt[:, 1]
        in3 = (secs[rank[:, :3]] == tsec[:, None]).any(1)

        def answer_stage(chosen):
            """per query: top1 item, its score, margin to a different answer, right@1, right in top-2."""
            res = []
            for k in range(len(S)):
                if chosen[k] < 0:
                    res.append(None); continue
                m = np.where(isec == chosen[k])[0]
                sc = S[k, m]; o = np.argsort(-sc)[:20]; it = m[o]
                s1 = sc[o[0]]
                same = (eqi[it] @ eqi[it[0]]) >= E2.ANS_EQ
                comp = sc[o][~same]
                mg = s1 - (comp.max() if len(comp) else -np.inf)
                r1 = bool(eqi[it[0]] @ tgt_eq[k] >= E2.ANS_EQ) or (k < nq and ids[it[0]] == qs[l][k][1])
                r2 = r1 or (len(it) > 1 and (bool(eqi[it[1]] @ tgt_eq[k] >= E2.ANS_EQ) or (k < nq and ids[it[1]] == qs[l][k][1])))
                res.append((s1, mg, r1, r2))
            return res
        # step 1 decisions for a given delta_s (user picks the right section if shown)
        def chosen_for(delta_s):
            auto = sec_margin >= delta_s
            ch = np.where(auto, top_sec, np.where(in3, tsec, -1))
            return ch, auto
        # tune tau_off: highest value with <= OFF_POS_MAX of in-bank tune queries rejected
        pos_t = (kind == "in_bank") & (half == "tune")
        tau_off = float(np.quantile(sec_best[pos_t], OFF_POS_MAX))
        delta_s = sec_cfg[f"{NAME}|{l}"]["res"][str(lam)]["in_bank"]["skip"]["delta"]
        chosen, auto = chosen_for(delta_s)
        chosen = np.where(sec_best < tau_off, -2, chosen)                       # -2 = off-topic
        ans = answer_stage(np.where(chosen >= 0, chosen, -1))
        s1 = np.array([a[0] if a else -9 for a in ans]); mg = np.array([a[1] if a else -9 for a in ans])
        r1 = np.array([a[2] if a else False for a in ans]); r2 = np.array([a[3] if a else False for a in ans])
        out[l] = {}
        for p_new in P_NEWS:
            # direct-answer thresholds on the tune half: weighted mix of in-bank and NEW questions
            wt = np.zeros(len(S))
            inb = (kind == "in_bank") & (half == "tune") & (chosen >= 0)
            new = np.isin(kind, ["new_sealion", "new_nllb"]) & (half == "tune") & (chosen >= 0)
            wt[inb] = (1 - p_new) / max(1, inb.sum()); wt[new] = p_new / max(1, new.sum())
            best = None
            for t in np.round(np.arange(0.6, 2.4, 0.02), 2):
                for dl in (0.0, 0.02, 0.05, 0.08, 0.12, 0.16, 0.2):
                    a = (s1 >= t) & (mg >= dl)
                    cov = (wt * a).sum()
                    if cov > 0 and (wt * (a & ~r1)).sum() / cov <= WRONG_MAX and (best is None or cov > best[2]):
                        best = (float(t), dl, float(cov))
            t, dl = (best[0], best[1]) if best else (9.0, 0.0)
            direct = (chosen >= 0) & (s1 >= t) & (mg >= dl)
            dym = (chosen >= 0) & ~direct                                  # suggestions + "None of these"
            res = {"params": {"w": w, "beta": b, "gamma": g, "lambda": lam, "delta_s": delta_s, "tau_off": round(tau_off, 3),
                              "t": t, "delta": dl, "p_new": p_new}}
            out[l][str(p_new)] = res
            _outcomes(res, kind, half, auto, chosen, tsec, direct, dym, r1, r2)
            print(f"{l} p_new={p_new}: params {res['params']}")
            for kd in ("in_bank", "new_sealion", "new_nllb", "negative"):
                r = res[kd]
                print(f"   {kd:12s} n={r['n']:5d} | sec auto {r['section_auto']:.2f} asked {r['section_asked']:.2f} not shown "
                      f"{r['section_not_shown']:.2f} off-topic {r['off_topic']:.2f} | DIRECT right {r['direct_right']:.3f} "
                      f"WRONG {r['direct_wrong']:.3f} | suggest: hit {r['suggest_right_in_2']:.3f}, none-> page "
                      f"{r['suggest_none_page']:.3f}", flush=True)
    json.dump(out, open(os.path.join(D, "flow.json"), "w"), indent=1)


def _outcomes(res, kind, half, auto, chosen, tsec, direct, dym, r1, r2):
        for kd in ("in_bank", "new_sealion", "new_nllb", "negative"):
            m = (kind == kd) & ((half == "test") | (kd == "negative"))
            n = max(1, m.sum())
            right_sec = chosen == tsec
            res[kd] = {
                "n": int(m.sum()),
                "section_auto": float((m & auto & (chosen >= 0)).sum() / n),
                "section_asked": float((m & ~auto & (chosen >= 0)).sum() / n),
                "off_topic": float((m & (chosen == -2)).sum() / n),
                "section_not_shown": float((m & (chosen == -1)).sum() / n),
                "direct_right": float((m & direct & r1).sum() / n), "direct_wrong": float((m & direct & ~r1).sum() / n),
                "suggest_right_in_2": float((m & dym & r2).sum() / n),
                "suggest_none_page": float((m & dym & ~r2).sum() / n),            # -> section page, "not covered"
                "page_section_right": float((m & dym & ~r2 & right_sec).sum() / n),
            }


if __name__ == "__main__":
    main()
