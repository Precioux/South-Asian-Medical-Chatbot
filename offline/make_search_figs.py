#!/usr/bin/env python
"""Figures + numbers for the search part of the offline report (out/offline/report/index.html, sections 5-6).
    <emb python> offline/make_search_figs.py     -> out/offline/report/figs/15-19_*.png, out/offline/report/search_numbers.json
Reads out/offline/search/ (search_eval.py, search_offtopic.py, search_flow.py) and out/offline/search_uncleaned/.
Palette: dataviz reference palette (as offline/make_report_figs.py); languages en/km/lo/vi = fixed slots."""
import json, os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(ROOT, "out", "offline", "search")
F = os.path.join(ROOT, "out", "offline", "report", "figs")
LANGS = ["en", "km", "lo", "vi"]
NAME = {"en": "English", "km": "Khmer", "lo": "Lao", "vi": "Vietnamese"}
COL = {"km": "#257de0", "lo": "#f47230", "vi": "#00b894", "en": "#6a4ce2"}    # slots 1,2,3 as before; en = violet
SER = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
GREY = "#b4b4b4"
TXT, TXT2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": TXT2, "axes.labelcolor": TXT, "xtick.color": TXT2,
                     "ytick.color": TXT2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.8,
                     "axes.axisbelow": True, "figure.dpi": 150, "savefig.bbox": "tight", "legend.frameon": False})


def lj(p):
    return json.load(open(os.path.join(S, p)))


def pct(x):
    return round(100 * x, 1)


def title(ax, t):
    ax.set_title(t, loc="left", fontsize=11, color=TXT)


def label_bars(ax, bars, fmt="{:.0f}"):
    for b in bars:
        h = b.get_height()
        ax.annotate(fmt.format(h), (b.get_x() + b.get_width() / 2, h), xytext=(0, 3), textcoords="offset points",
                    ha="center", va="bottom", fontsize=8.5, color=TXT)


def main():
    os.makedirs(F, exist_ok=True)
    R = {n: lj(f"results.{n}.json") for n in ("base", "ft-all", "ft-odd", "split-ft-all", "split-ft-odd")}
    flow, off = lj("flow.json"), lj("offtopic.json")
    num = {}
    ib = lambda n, v, l, m="secfirst_answer@1", k="in_bank": R[n][l][v]["metrics"][k][m]
    # ---- 15: step by step
    steps = ["Base model,\nbest match", "+ section\nfirst", "+ reranker", "+ fine-tuned\nmodel (split)", "right answer\namong 3\nsuggestions"]
    vals = {l: [ib("base", "norerank", l, "flat_answer@1"), ib("base", "norerank", l), ib("base", "rerank_qa", l),
                ib("split-ft-all", "rerank_qa", l), flow[l]["3"]["in_bank"]["right_in_suggestions"]] for l in LANGS}
    num["steps"] = {l: [pct(v) for v in vals[l]] for l in LANGS}
    fig, ax = plt.subplots(figsize=(8.2, 4.2))
    ends = sorted(LANGS, key=lambda l: vals[l][-1])
    pos, last = {}, -1e9
    for l in ends:                                   # spread end labels at least 1.6 points apart
        pos[l] = max(100 * vals[l][-1], last + 1.6); last = pos[l]
    for l in LANGS:
        y = [100 * v for v in vals[l]]
        ax.plot(range(5), y, color=COL[l], lw=2, marker="o", ms=6, label=NAME[l])
        ax.annotate(f"{NAME[l]} {y[-1]:.1f}", (4, y[-1]), xytext=(12, 0), textcoords="offset points", va="center",
                    fontsize=8.5, color=TXT)
        ax.texts[-1].xy = (4, y[-1]); ax.texts[-1].set_position((12, (pos[l] - y[-1]) * 4.2))
    ax.set_xticks(range(5)); ax.set_xticklabels(steps, fontsize=8.5)
    ax.set_ylim(60, 100); ax.set_ylabel("% right answer (in-bank questions)")
    ax.set_xlim(-0.2, 5.1)
    title(ax, "Each search decision, cumulative (test half: even sections)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.25), ncols=4, fontsize=8.5)
    fig.savefig(os.path.join(F, "15_search_steps.png")); plt.close(fig)
    # ---- 16: why split mode
    cfg = [("Base model\n+ reranker", "base"), ("Fine-tuned model\n+ reranker", "ft-all"), ("Split: base for section,\nfine-tuned inside", "split-ft-all")]
    m1 = [np.mean([ib(n, "rerank_qa", l) for l in LANGS]) for _, n in cfg]
    m2 = [np.mean([ib(n, "rerank_qa", l, "section@3", "new_sealion") for l in LANGS]) for _, n in cfg]
    num["split"] = {n: {"inbank_at1": pct(a), "new_section3": pct(b)} for (_, n), a, b in zip(cfg, m1, m2)}
    num["split_by_lang"] = {n: {l: {"inbank_at1": pct(ib(n, "rerank_qa", l)), "inbank_at2": pct(ib(n, "rerank_qa", l, "secfirst_answer@2")),
                                    "new_section3": pct(ib(n, "rerank_qa", l, "section@3", "new_sealion")),
                                    "neg_rejected_own_gate": pct(R[n][l]["rerank_qa"]["flow_0.5"]["negative"]["off_topic"])}
                                for l in LANGS} for n in R}
    fig, ax = plt.subplots(figsize=(7.4, 3.8))
    x = np.arange(3); w = 0.36
    b1 = ax.bar(x - w / 2 - 0.01, [100 * v for v in m1], w, color=SER[0], label="in-bank questions: right answer at #1")
    b2 = ax.bar(x + w / 2 + 0.01, [100 * v for v in m2], w, color=SER[1], label="NEW questions: right section in top 3")
    label_bars(ax, b1); label_bars(ax, b2)
    ax.set_xticks(x); ax.set_xticklabels([c for c, _ in cfg], fontsize=8.5); ax.set_ylim(0, 100); ax.set_ylabel("%, mean of 4 languages")
    title(ax, "The fine-tuned model is better inside a section, worse at finding it")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncols=2, fontsize=8.5)
    fig.savefig(os.path.join(F, "16_split_mode.png")); plt.close(fig)
    # ---- 17: why no direct answer: best possible wrong-rate vs coverage (thresholds chosen on the TEST half = best case)
    fig, axs = plt.subplots(1, 2, figsize=(9, 3.6), sharey=True)
    num["direct"] = {}
    for ax, mix, ttl in ((axs[0], 0.0, "Only in-bank questions"), (axs[1], 0.5, "Half of the questions NEW")):
        for l in LANGS:
            z = np.load(os.path.join(S, f"flow_queries.{l}.npz"))
            kind, half, chosen, s1, mg, hit1 = z["kind"], z["half"], z["chosen"], z["s1"], z["mg"], z["hit"][:, 0]
            ok = (half == "test") & (chosen >= 0)
            inb, new = ok & np.isin(kind, ["in_bank", "in_bank_nllb"]), ok & np.isin(kind, ["new_sealion", "new_nllb"])
            wt = np.zeros(len(kind))
            wt[inb] = (1 - mix) / inb.sum()
            if mix:
                wt[new] = mix / new.sum()
            pts = []
            for dl in (0.0, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3):
                for t in np.quantile(s1[ok], np.linspace(0, 0.995, 120)):
                    a = (s1 >= t) & (mg >= dl) & ok
                    cov = (wt * a).sum()
                    if cov > 0.005:
                        pts.append((cov, (wt * (a & ~hit1)).sum() / cov))
            pts.sort()
            front, best = [], 1.0
            for c, e in reversed(pts):                      # lowest wrong rate reachable at >= this coverage
                best = min(best, e); front.append((c, best))
            front = front[::-1]
            cx, ey = [100 * c for c, _ in front], [100 * e for _, e in front]
            ax.plot(cx, ey, color=COL[l], lw=2, label=NAME[l])
            cov5 = max([c for c, e in front if e <= 0.05], default=0.0)
            num["direct"].setdefault(str(mix), {})[l] = pct(cov5)
        ax.axhline(5, color=TXT2, lw=1, ls="--")
        ax.annotate("5% wrong", (100, 5), xytext=(-2, 3), textcoords="offset points", ha="right", fontsize=8, color=TXT2)
        ax.set_xlim(0, 100); ax.set_ylim(0, 40); ax.set_xlabel("% of questions answered directly")
        title(ax, ttl)
    axs[0].set_ylabel("% wrong among direct answers")
    axs[1].legend(loc="upper left", fontsize=8.5)
    fig.savefig(os.path.join(F, "17_direct_answers.png")); plt.close(fig)
    # ---- 18: off-topic gate
    gates = [("base_sec", "Base model\nsection score"), ("ft_sec", "Fine-tuned\nsection score"), ("clf", "Out-of-scope\nclassifier"),
             ("ft_sec+clf", "Fine-tuned score\nOR classifier\n(chosen)")]
    mets = [("neg_expert", "paediatric questions rejected (want high)", SER[0]), ("neg_offtopic", "off-topic / unsafe rejected (want high)", SER[2]),
            ("new_sealion", "NEW in-guideline questions rejected (want low)", GREY)]
    num["gate"] = {g: {m: pct(np.mean([off[l][g][m] for l in LANGS])) for m, _, _ in mets} for g, _ in gates}
    num["gate_by_lang"] = {g: {l: {m: pct(off[l][g][m]) for m, _, _ in mets} for l in LANGS} for g, _ in gates}
    fig, ax = plt.subplots(figsize=(8.2, 4))
    x = np.arange(len(gates)); w = 0.26
    for k, (m, lab, c) in enumerate(mets):
        bars = ax.bar(x + (k - 1) * (w + 0.02), [num["gate"][g][m] for g, _ in gates], w, color=c, label=lab)
        label_bars(ax, bars)
    ax.set_xticks(x); ax.set_xticklabels([t for _, t in gates], fontsize=8.5); ax.set_ylim(0, 100); ax.set_ylabel("%, mean of 4 languages")
    title(ax, "Off-topic gate (thresholds set from in-bank questions only)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.27), ncols=2, fontsize=8.5)
    fig.savefig(os.path.join(F, "18_offtopic_gate.png")); plt.close(fig)
    # ---- 19: final flow outcomes
    kinds = [("in_bank", "In-bank question\n(reworded)"), ("in_bank_nllb", "In-bank question\n(other MT wording)"),
             ("new_sealion", "NEW question\n(not in bank)"), ("negative", "Out of scope\n(57 real)")]
    segs = [("right_in_suggestions", "right answer among 3 suggestions"),
            ("none_of_these_right_section_page", '"None of these" -> right section page'),
            ("none_of_these_wrong_section_page", '"None of these" -> other section page'),
            ("section_not_shown", "section not in top 3 -> not covered"),
            ("rejected_off_topic", 'rejected: "not in this guideline"')]
    avg = {k: {s: np.mean([flow[l]["3"][k][s] for l in LANGS]) for s, _ in segs} for k, _ in kinds}
    num["flow"] = {k: {s: pct(v) for s, v in d.items()} for k, d in avg.items()}
    num["flow_by_lang"] = {l: {k: {s: pct(flow[l]["3"][k][s]) for s, _ in segs + [("right_at_1", "")]} for k, _ in kinds} for l in LANGS}
    num["flow_2_vs_3"] = {l: {r: pct(flow[l][r]["in_bank"]["right_in_suggestions"]) for r in ("2", "3")} for l in LANGS}
    num["adaptive"] = {l: flow[l]["adaptive_curve"] for l in LANGS}
    fig, ax = plt.subplots(figsize=(9, 3.6))
    y = np.arange(len(kinds))[::-1]
    left = np.zeros(len(kinds))
    for (s, lab), c in zip(segs, SER):
        v = np.array([100 * avg[k][s] for k, _ in kinds])
        ax.barh(y, v, left=left, color=c, height=0.6, label=lab, edgecolor="white", linewidth=2)
        for yi, vi, li in zip(y, v, left):
            if vi >= 6:
                ax.text(li + vi / 2, yi, f"{vi:.0f}", ha="center", va="center", fontsize=8.5, color="white")
        left += v
    ax.set_yticks(y); ax.set_yticklabels([t for _, t in kinds], fontsize=8.5); ax.set_xlim(0, 100)
    ax.set_xlabel("% of questions, mean of 4 languages"); ax.grid(axis="y", visible=False); ax.grid(axis="x", visible=True)
    title(ax, "Where each kind of question ends up (final flow, test half)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.22), ncols=2, fontsize=8.5)
    fig.savefig(os.path.join(F, "19_final_flow.png")); plt.close(fig)
    # ---- extra numbers for tables
    num["rerank_q_vs_qa"] = {l: {v: pct(ib("base", v, l)) for v in ("norerank", "rerank_q", "rerank_qa")} for l in LANGS}
    num["ft_odd"] = {l: {n: pct(ib(n, "rerank_qa", l)) for n in ("ft-odd", "ft-all")} for l in LANGS}
    num["nllb_wording"] = {l: {n: pct(ib(n, v, l, "secfirst_answer@1", "in_bank_nllb")) for n, v in
                               (("base", "norerank"), ("base", "rerank_qa"), ("split-ft-all", "rerank_qa"))} for l in LANGS}
    un = os.path.join(ROOT, "out", "offline", "search_uncleaned", "results.base.json")
    if os.path.exists(un):
        U = json.load(open(un))
        num["cleaning"] = {l: {"uncleaned": {m: pct(U[l]["norerank"]["metrics"]["in_bank"][m]) for m in ("flat_answer@1", "secfirst_answer@1", "secfirst_answer@2")},
                               "cleaned": {m: pct(R["base"][l]["norerank"]["metrics"]["in_bank"][m]) for m in ("flat_answer@1", "secfirst_answer@1", "secfirst_answer@2")}}
                           for l in LANGS}
    json.dump(num, open(os.path.join(ROOT, "out", "offline", "report", "search_numbers.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in num.items() if k in ("steps", "split", "direct", "gate", "flow", "cleaning")}, indent=1))


if __name__ == "__main__":
    main()
