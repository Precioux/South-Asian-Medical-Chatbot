#!/usr/bin/env python
"""PNG figures for the offline-mode report, from out/offline/report_data.json (offline/report_data.py).
    <bt python> offline/make_report_figs.py        -> out/offline/report/figs/*.png
Colours: reference palette (dataviz skill): languages = slots 1-3 (blue, orange, aqua; all-pairs CVD-safe),
before = neutral grey, after = blue. Values are direct-labelled; one y-axis per chart."""
import json, os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
O = os.path.join(ROOT, "out", "offline")
F = os.path.join(O, "report", "figs")
LANG_NAME = {"km": "Khmer", "lo": "Lao", "vi": "Vietnamese"}
LANG_COL = {"km": "#257de0", "lo": "#f47230", "vi": "#00b894"}
BEFORE, AFTER = "#b4b4b4", "#257de0"
TXT, TXT2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": TXT2, "axes.labelcolor": TXT, "xtick.color": TXT2,
                     "ytick.color": TXT2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.8,
                     "axes.axisbelow": True, "figure.dpi": 150, "savefig.bbox": "tight", "legend.frameon": False})


def label_bars(ax, bars, fmt="{:g}"):
    for b in bars:
        h = b.get_height()
        ax.annotate(fmt.format(h), (b.get_x() + b.get_width() / 2, h), xytext=(0, 3), textcoords="offset points",
                    ha="center", va="bottom", fontsize=8.5, color=TXT)


def before_after(ax, cats, before, after, title, ylabel, fmt="{:g}", labels=("before", "after")):
    x = range(len(cats))
    w = 0.36
    b1 = ax.bar([i - w / 2 - 0.01 for i in x], before, w, color=BEFORE, label=labels[0])
    b2 = ax.bar([i + w / 2 + 0.01 for i in x], after, w, color=AFTER, label=labels[1])
    label_bars(ax, b1, fmt); label_bars(ax, b2, fmt)
    ax.set_xticks(list(x)); ax.set_xticklabels(cats)
    ax.set_title(title, loc="left", fontsize=11, color=TXT); ax.set_ylabel(ylabel)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncols=2, fontsize=8.5)   # below: never over bars
    ax.set_ylim(0, max(max(before), max(after), 1) * 1.15)


def save(fig, name):
    os.makedirs(F, exist_ok=True)
    fig.savefig(os.path.join(F, name))
    plt.close(fig)
    print("wrote", name)


def main():
    d = json.load(open(os.path.join(O, "report_data.json"), encoding="utf-8"))
    langs = ["km", "lo", "vi"]
    names = [LANG_NAME[l] for l in langs]
    code = {"khm": "km", "lao": "lo", "vie": "vi"}

    if "model_choice" in d:                                      # 1. model choice
        systems = ["NLLB-1.3B", "NLLB-3.3B", "Qwen3-VL-8B", "Sailor2-20B-Chat", "SEA-LION-v4-27B-IT"]
        fig, ax = plt.subplots(figsize=(8.2, 3.4))
        w = 0.26
        for k, l in enumerate(langs):
            vals = []
            for s in systems:
                r = next((x for x in d["model_choice"] if x["system"] == s and code.get(x["lang"]) == l), None)
                vals.append(100 * r["all_ok"] / r["n"] if r else 0)
            bars = ax.bar([i + (k - 1) * (w + 0.02) for i in range(len(systems))], vals, w, color=LANG_COL[l],
                          label=LANG_NAME[l])
            label_bars(ax, bars, "{:.0f}")
        ax.set_xticks(range(len(systems))); ax.set_xticklabels([s.replace("-Chat", "").replace("-IT", "") for s in systems])
        ax.set_ylim(0, 112); ax.set_ylabel("chunks passing all checks (%)")
        ax.set_title("Model choice: English -> Khmer / Lao / Vietnamese, 100 guideline chunks", loc="left", fontsize=11)
        ax.legend(loc="upper left", ncols=3)
        save(fig, "01_model_choice.png")

    if "script_mask" in d:                                       # 2. script mask
        sm = d["script_mask"]
        fig, ax = plt.subplots(figsize=(5.2, 3.2))
        before_after(ax, names, [sm[l]["before"] for l in langs], [sm[l]["after"] for l in langs],
                     "Foreign-script letters (Thai in Lao, Telugu in Khmer)", "chunks affected (of 20)",
                     labels=("no mask", "script mask"))
        save(fig, "02_script_mask.png")

    if "redo" in d:                                              # 3. context removed + stricter prompt
        r = d["redo"]
        fig, axs = plt.subplots(1, 2, figsize=(9.4, 3.2))
        before_after(axs[0], names, [r[l]["before"].get("added_content", 0) for l in langs],
                     [r[l]["after"].get("added_content", 0) for l in langs], "Added content (text not in the English)",
                     "chunks", labels=("first translation", "re-translated, new prompt"))
        before_after(axs[1], names, [r[l]["before"].get("numbers", 0) for l in langs],
                     [r[l]["after"].get("numbers", 0) for l in langs], "Numbers missing", "chunks",
                     labels=("first translation", "re-translated, new prompt"))
        fig.suptitle("Re-translation of the 240 flagged chunks (selected because they failed: not an ablation)",
                     x=0.01, ha="left", fontsize=9, color=TXT2, y=1.04)
        save(fig, "03_context_fix.png")

    if "ablation_context" in d:                                  # 3b. controlled comparison (replaces 3 as evidence)
        ab = d["ablation_context"]
        fig, axs = plt.subplots(1, 2, figsize=(9.4, 3.3))
        variants = [("A", "previous-chunk text, old prompt", "#b4b4b4"), ("B", "no previous-chunk text", "#7fb0ea"),
                    ("C", "no previous-chunk text + stop rule", AFTER)]
        for ax, chk, title in ((axs[0], "added_content", "Added content"), (axs[1], "numbers", "Numbers missing")):
            w = 0.26
            for k, (v, lab, col) in enumerate(variants):
                vals = [ab.get(f"{l}|{v}", {}).get("fails", {}).get(chk, 0) for l in langs]
                bars = ax.bar([i + (k - 1) * (w + 0.02) for i in range(len(langs))], vals, w, color=col, label=lab)
                label_bars(ax, bars)
            ax.set_xticks(range(len(langs))); ax.set_xticklabels(names)
            ax.set_title(f"{title} (150 random chunks)", loc="left", fontsize=11); ax.set_ylabel("chunks")
            ax.set_ylim(0, max(max(ab[f"{l}|{v}"]["fails"].get(chk, 0) for l in langs for v in "ABC"), 1) * 1.3)
        axs[0].legend(loc="upper center", bbox_to_anchor=(1.1, -0.12), ncols=3, fontsize=8.5)
        save(fig, "03b_context_ablation.png")

    if "normalisation" in d:                                     # 4. unit normalisation
        n = d["normalisation"]
        fig, ax = plt.subplots(figsize=(5.2, 3.2))
        before_after(ax, names, [n[l]["units_raw"] for l in langs], [n[l]["units_norm"] for l in langs],
                     "Units not written as abbreviations", "chunks flagged", labels=("model output", "normalised"))
        save(fig, "04_units.png")

    if "final_chunks" in d:                                      # 5. final chunk translation quality
        fc = d["final_chunks"]
        checks = ["numbers", "units", "drugs", "script", "added_content", "negation", "too_short", "foreign_script"]
        fig, ax = plt.subplots(figsize=(8.6, 3.4))
        w = 0.26
        for k, l in enumerate(langs):
            bars = ax.bar([i + (k - 1) * (w + 0.02) for i in range(len(checks))], [fc[l]["fails"].get(c, 0) for c in checks],
                          w, color=LANG_COL[l], label=f"{LANG_NAME[l]}: {100 * fc[l]['all_pass'] / fc[l]['chunks']:.1f}% pass all")
            label_bars(ax, bars)
        ax.set_xticks(range(len(checks))); ax.set_xticklabels([c.replace("_", " ") for c in checks], rotation=0, fontsize=8.5)
        ax.set_ylabel("chunks still failing (of 1,626)")
        ax.set_title("Chunk translations: what is still flagged for native review", loc="left", fontsize=11)
        ax.legend(loc="upper right")
        save(fig, "05_final_chunks.png")

    if "qa_copy_bug" in d:                                       # 6. Q&A copy bug
        q = d["qa_copy_bug"]
        fig, ax = plt.subplots(figsize=(5.6, 3.2))
        vals_b = [100 * q["before"]["first_pass_fail"] / q["before"]["items"], 100 * q["before"]["fallback"] / q["before"]["items"]]
        vals_a = [100 * q["after"]["first_pass_fail"] / q["after"]["items"], 100 * q["after"]["fallback"] / q["after"]["items"]]
        before_after(ax, ["first-pass failures", "needed the fallback"], vals_b, vals_a,
                     "Q&A translation (Khmer): JSON in = JSON out vs plain-text items", "% of items", "{:.0f}",
                     labels=("same JSON keys (copied English)", "plain-text items"))
        save(fig, "06_qa_copy_bug.png")

    if "qa_funnel" in d:                                         # 7. Q&A funnel
        f = d["qa_funnel"]
        b = f.get("build", {})
        steps = [("generated", f["generated"]),
                 ("evidence in chunk", f["generated"] - f["drop_evidence"]),
                 ("answer numbers in chunk", f["generated"] - f["drop_evidence"] - f["drop_answer_number"]),
                 ("passed the judge", f["after_judge"])]
        if b.get("kept"):
            steps.append(("in the bank (dedup, consistency)", b["kept"]))
        fig, ax = plt.subplots(figsize=(7.6, 2.9))
        ax.grid(axis="x"); ax.grid(axis="y", visible=False)
        bars = ax.barh([s for s, _ in steps][::-1], [v for _, v in steps][::-1], color=AFTER, height=0.55)
        for bar in bars:
            ax.annotate(f"{bar.get_width():,.0f}", (bar.get_width(), bar.get_y() + bar.get_height() / 2), xytext=(4, 0),
                        textcoords="offset points", va="center", fontsize=8.5, color=TXT)
        ax.set_xlabel("English Q&A items")
        ax.set_title(f"Q&A bank: from {f['generated']:,} generated items to the bank", loc="left", fontsize=11)
        ax.set_xlim(0, f["generated"] * 1.15)
        save(fig, "07_qa_funnel.png")

    if d.get("qa_final"):                                        # 8. Q&A translation pass rates
        qf = d["qa_final"]
        ls = [l for l in langs if l in qf]
        fig, ax = plt.subplots(figsize=(5.2, 3.2))
        bars = ax.bar([LANG_NAME[l] for l in ls], [100 * qf[l]["all_pass"] / qf[l]["items"] for l in ls],
                      0.5, color=[LANG_COL[l] for l in ls])
        label_bars(ax, bars, "{:.1f}")
        ax.set_ylim(0, 110); ax.set_ylabel("items passing all checks (%)")
        ax.set_title("Q&A translations passing all automatic checks", loc="left", fontsize=11)
        save(fig, "08_qa_final.png")

    if "audit_bt" in d:                                          # 9. back-translation chrF++
        a = d["audit_bt"]
        kinds = [("chunk", "chunks"), ("qa_q", "questions"), ("qa_p", "paraphrases"), ("qa_a", "answers")]
        fig, ax = plt.subplots(figsize=(8.6, 3.4))
        pos, data, cols = [], [], []
        for i, (k, _) in enumerate(kinds):
            for j, l in enumerate(langs):
                v = a.get(f"{l}|{k}", {}).get("chrf")
                if v:
                    pos.append(i * 4 + j); data.append(v); cols.append(LANG_COL[l])
        bp = ax.boxplot(data, positions=pos, widths=0.7, patch_artist=True, showfliers=False,
                        medianprops={"color": TXT, "linewidth": 1.2})
        for patch, c in zip(bp["boxes"], cols):
            patch.set_facecolor(c); patch.set_edgecolor(c); patch.set_alpha(0.75)
        ax.set_xticks([i * 4 + 1 for i in range(len(kinds))]); ax.set_xticklabels([n for _, n in kinds])
        ax.set_ylabel("back-translation chrF++ vs English")
        ax.set_ylim(0, 105)
        for l in langs:
            ax.bar(0, 0, color=LANG_COL[l], label=LANG_NAME[l])
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncols=3, fontsize=8.5)
        ax.set_title("Round trip (30% sample): back-translation vs the English original", loc="left", fontsize=11)
        save(fig, "09_backtranslation.png")

    if "audit_qe" in d:                                          # 10. meaning check
        qe = d["audit_qe"]
        fig, ax = plt.subplots(figsize=(7.2, 3.2))
        sev = [("none", "#257de0"), ("minor", "#f2a600"), ("major", "#ec4647")]
        rows = [l for l in langs if l in qe][::-1]                  # Khmer on top, as in the other charts
        left = [0] * len(rows)
        for s, c in sev:
            vals = [100 * qe[l].get(s, 0) / max(1, sum(qe[l].values())) for l in rows]
            ax.barh([LANG_NAME[l] for l in rows], vals, left=left, color=c, label=s, height=0.55, edgecolor="white",
                    linewidth=2)
            left = [a_ + b_ for a_, b_ in zip(left, vals)]
        ax.set_xlim(0, 100); ax.set_xlabel("% of sampled texts"); ax.grid(axis="x"); ax.grid(axis="y", visible=False)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncols=3, fontsize=8.5)
        ax.set_title("Direct meaning check (30% sample)", loc="left", fontsize=11)
        save(fig, "10_meaning_check.png")


def embed_figs():
    E = os.path.join(O, "embed")
    langs = ["en", "km", "lo", "vi"]
    names = {"en": "English", "km": "Khmer", "lo": "Lao", "vi": "Vietnamese"}
    p = os.path.join(E, "eval2.json")
    if os.path.exists(p):                                         # 11. embedder comparison, right answer @1
        e2 = json.load(open(p))
        models = ["BGE-M3", "SEA-LION-Embed-300M", "EmbeddingGemma-2", "mE5-small", "LaBSE"]
        cols = {"BGE-M3": "#257de0", "SEA-LION-Embed-300M": "#f47230", "EmbeddingGemma-2": "#00b894",
                "mE5-small": "#b4b4b4", "LaBSE": "#8c8c8c"}
        fig, ax = plt.subplots(figsize=(9.0, 3.5))
        w = 0.16
        for k, m in enumerate(models):
            vals = [100 * e2[m][l][str(e2[m][l]["best_w"])]["answer@1"] for l in langs]
            bars = ax.bar([i + (k - 2) * (w + 0.01) for i in range(4)], vals, w, color=cols[m], label=m)
            label_bars(ax, bars, "{:.0f}")
        ax.set_xticks(range(4)); ax.set_xticklabels([names[l] for l in langs]); ax.set_ylim(0, 100)
        ax.set_ylabel("right answer at top-1 (%)")
        ax.set_title("Embedders: question-to-question search, hybrid (queries in the bank, reworded)", loc="left", fontsize=11)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncols=5, fontsize=8.5)
        save(fig, "11_embedders.png")
    need = [os.path.join(E, f) for f in ("eval2.json", "eval4.json", "crosslingual.json", "hierarchical.json", "combined.json")]
    if all(os.path.exists(x) for x in need):                     # 13. search method comparison (BGE-M3)
        e2, e4, cl, hi, cb = (json.load(open(x)) for x in need)
        m = "BGE-M3"
        methods = [
            ("dense, own language", "#b4b4b4", lambda l: e2[m][l]["0.0"]["by_half"]["test"]),
            ("+ lexical (hybrid)", "#7fb0ea", lambda l: e2[m][l][str(e2[m][l]["best_w"])]["by_half"]["test"]),
            ("+ answer & chunk terms", "#257de0", lambda l: e4[m][l]["variants"][e4[m][l]["best"]]["test"]["answer"]),
            ("section first (top-3), then answer", "#00b894", lambda l: hi[f"{m}|{l}"]["overall_top3sections_then_answer@1"]),
        ]
        fig, ax = plt.subplots(figsize=(10.4, 3.8))
        w = 0.135
        for k, (lab, col, f) in enumerate(methods):
            xs, vals = [], []
            for i, l in enumerate(langs):
                v = f(l)
                if v is not None:
                    xs.append(i + (k - 1.5) * (w + 0.01)); vals.append(100 * v)
            bars = ax.bar(xs, vals, w, color=col, label=lab)
            label_bars(ax, bars, "{:.0f}")
        ax.set_xticks(range(4)); ax.set_xticklabels([names[l] for l in langs]); ax.set_ylim(50, 92)
        ax.set_ylabel("right answer at top-1 (%)")
        ax.set_title("Search methods, BGE-M3 (queries in the bank, reworded)", loc="left", fontsize=11)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncols=3, fontsize=8.5)
        save(fig, "13_search_methods.png")

    need = [os.path.join(E, f) for f in ("eval2.json", "section.json", "crossall.json")]
    if all(os.path.exists(x) for x in need):                     # 14. accuracy levels (BGE-M3)
        e2, sc, ca = (json.load(open(x)) for x in need)
        m = "BGE-M3"
        fig, axs = plt.subplots(1, 2, figsize=(11.6, 3.9), gridspec_kw={"width_ratios": [1.25, 1]})
        lv = [("item@1", "same item", "#b4b4b4"), ("answer@1", "right answer", "#257de0"),
              ("chunk@1", "same chunk (citation)", "#7fb0ea"), ("section@1", "same section", "#00b894")]
        ax = axs[0]; w = 0.16
        for k, (key, lab, col) in enumerate(lv):
            vals = [100 * e2[m][l][str(e2[m][l]["best_w"])][key] for l in langs]
            bars = ax.bar([i + (k - 2) * (w + 0.01) for i in range(4)], vals, w, color=col, label=lab)
            label_bars(ax, bars, "{:.0f}")
        vals = [100 * ca[l]["own"]["flat@1"] for l in langs]       # leakage-free, paraphrase queries only
        bars = ax.bar([i + 2 * (w + 0.01) for i in range(4)], vals, w, color="#6a4ce2", label="right answer, leakage-free test")
        label_bars(ax, bars, "{:.0f}")
        ax.set_xticks(range(4)); ax.set_xticklabels([names[l] for l in langs]); ax.set_ylim(0, 105)
        ax.set_ylabel("% of queries, top-1"); ax.set_title("Accuracy levels, questions in the bank", loc="left", fontsize=11)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncols=3, fontsize=8)
        ax = axs[1]; w = 0.2
        grp = [("in_bank", "@1", "in bank, top 1", "#7fb0ea"), ("in_bank", "@3", "in bank, top 3", "#257de0"),
               ("new_sealion", "@1", "new question, top 1", "#f9c77f"), ("new_sealion", "@3", "new question, top 3", "#f47230")]
        for k, (g, at, lab, col) in enumerate(grp):
            vals = []
            for l in langs:
                r = sc[f"{m}|{l}"]; vals.append(100 * r["res"][str(r["lambda"])][g]["test"][at])
            bars = ax.bar([i + (k - 1.5) * (w + 0.01) for i in range(4)], vals, w, color=col, label=lab)
            label_bars(ax, bars, "{:.0f}")
        ax.set_xticks(range(4)); ax.set_xticklabels([names[l] for l in langs]); ax.set_ylim(0, 105)
        ax.set_title("Section step: right section suggested", loc="left", fontsize=11)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncols=2, fontsize=8)
        save(fig, "14_accuracy_levels.png")

    p = os.path.join(E, "flow.json")
    if os.path.exists(p):                                         # 12. where queries end up, safety-first flow
        fl = json.load(open(p))
        cats = [("direct_right", "stored answer, right", "#257de0"), ("suggest_right_in_2", "suggestion, right", "#7fb0ea"),
                ("suggest_none_page", "None of these -> section page", "#f2a600"), ("off_topic_or_none", "not covered / no section", "#b4b4b4"),
                ("direct_wrong", "stored answer, WRONG", "#ec4647")]
        fig, axs = plt.subplots(1, 2, figsize=(10, 3.4), sharey=True)
        for ax, kd, title in ((axs[0], "in_bank", "Question in the bank (reworded)"), (axs[1], "new_sealion", "New question (not in the bank)")):
            left = [0] * 4
            for key, lab, c in cats:
                vals = []
                for l in langs:
                    r = fl[l]["0.5"][kd]
                    v = r["off_topic"] + r["section_not_shown"] if key == "off_topic_or_none" else r[key]
                    vals.append(100 * v)
                ax.barh([names[l] for l in langs][::-1], vals[::-1], left=left[::-1], color=c, label=lab, height=0.55,
                        edgecolor="white", linewidth=1.5)
                left = [a + b for a, b in zip(left, vals)]
            ax.set_xlim(0, 100); ax.set_title(title, loc="left", fontsize=10.5); ax.grid(axis="x"); ax.grid(axis="y", visible=False)
            ax.set_xlabel("% of queries")
        axs[0].legend(loc="upper center", bbox_to_anchor=(1.05, -0.2), ncols=5, fontsize=8)
        fig.suptitle("Offline flow (BGE-M3, section step + 2 suggestions + section page), tuned for 50% new questions",
                     x=0.01, ha="left", fontsize=11, y=1.02)
        save(fig, "12_flow.png")


if __name__ == "__main__":
    embed_figs()
    main()
