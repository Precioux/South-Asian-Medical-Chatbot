#!/usr/bin/env python
"""Which automatic signal tells good translations from bad ones? chrF vs embedding cosine vs COMET vs the LLM check.
    <emb python> offline/audit_cosine.py [--audit-dir out/offline/audit] [--checker out/offline/checker_test/results.jsonl]
 -> <audit-dir>/cosine.json, cosine.md

Signals per translated text (audit sample, offline/audit.py):
  chrf      chrF of the back-translation vs the English (character overlap; penalises correct paraphrases)
  cos_bt    BGE-M3 cosine(back-translation, English)          (meaning, monolingual)
  cos_x     BGE-M3 cosine(translation, English)               (meaning, cross-lingual, no back-translation needed)
  comet     COMET score (out/offline/audit/comet.json), if present
Ground truth 1: the SEA-LION meaning check (none vs major). Weak: the same model translated the texts.
Ground truth 2 (independent): the checker test's injected errors (offline/test_checkers.py): clean translations vs
the same translations with one number changed / numbers swapped / a comparator flipped / a negation removed / a line
dropped. Only cos_x can be computed there (no back-translation of the mutated texts).
Reported: AUC (probability that a bad text scores lower than a good one; 0.5 = no signal, 1.0 = perfect).
"""
import argparse, collections, json, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def auc(bad, good):
    """P(score of a bad text < score of a good text), ties count half."""
    bad, good = np.asarray(bad, float), np.asarray(good, float)
    if not len(bad) or not len(good):
        return float("nan")
    allv = np.concatenate([bad, good])
    ranks = allv.argsort().argsort().astype(float) + 1
    # average ranks for ties
    for v in np.unique(allv):
        m = allv == v
        if m.sum() > 1:
            ranks[m] = ranks[m].mean()
    rb = ranks[:len(bad)].sum()
    return float(1 - (rb - len(bad) * (len(bad) + 1) / 2) / (len(bad) * len(good)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audit-dir", default="out/offline/audit")
    ap.add_argument("--checker", default="out/offline/checker_test/results.jsonl")
    a = ap.parse_args()
    P = lambda p: p if os.path.isabs(p) else os.path.join(ROOT, p)
    D = P(a.audit_dir)
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer("BAAI/bge-m3", cache_folder="/scratch/__USERNAME__/hf_cache/hub", device="cuda")
    enc = lambda t: m.encode(t, batch_size=64, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False)

    bt = [json.loads(l) for l in open(os.path.join(D, "bt.jsonl"), encoding="utf-8")]
    qe = {r["key"]: r["severity"] for r in map(json.loads, open(os.path.join(D, "qe.jsonl"), encoding="utf-8"))}
    cp = os.path.join(D, "comet.json")
    comet = json.load(open(cp)) if os.path.exists(cp) else {}
    E, B, T = enc([r["en"] for r in bt]), enc([r.get("bt") or "" for r in bt]), enc([r["tr"] for r in bt])
    rows = []
    for r, e, b, t in zip(bt, E, B, T):
        c = comet.get(r["key"])
        rows.append({"key": r["key"], "lang": r["lang"], "kind": r["key"].split("|")[0].split("_")[0],
                     "severity": qe.get(r["key"]), "chrf": r.get("chrf"), "cos_bt": float(e @ b), "cos_x": float(e @ t),
                     "comet": (c if isinstance(c, (int, float)) else (c or {}).get("score")) if c is not None else None})
    json.dump(rows, open(os.path.join(D, "cosine.json"), "w"), indent=0)
    sig = ["chrf", "cos_bt", "cos_x", "comet"]
    L = ["# Translation quality signals: chrF vs cosine vs COMET", "",
         "AUC = probability that a bad translation scores lower than a good one (0.5 = no signal, 1 = perfect).", "",
         "## 1. Against the SEA-LION meaning check (major vs none), audit sample", "",
         "Weak ground truth: SEA-LION also made the translations.", "",
         "| lang | n major / none | " + " | ".join(sig) + " |", "|---|---|" + "---|" * len(sig)]
    for lang in ("km", "lo", "vi", "all"):
        rs = [r for r in rows if lang in ("all", r["lang"])]
        bad = [r for r in rs if r["severity"] == "major"]
        good = [r for r in rs if r["severity"] == "none"]
        cells = []
        for s in sig:
            bb, gg = [r[s] for r in bad if r[s] is not None], [r[s] for r in good if r[s] is not None]
            cells.append(f"{auc(bb, gg):.3f}" if bb and gg else "-")
        L.append(f"| {lang} | {len(bad)} / {len(good)} | " + " | ".join(cells) + " |")
    L += ["", "Medians (good = none, bad = major):", ""]
    for s in sig:
        g = [r[s] for r in rows if r["severity"] == "none" and r[s] is not None]
        b = [r[s] for r in rows if r["severity"] == "major" and r[s] is not None]
        if g and b:
            L.append(f"- {s}: good {np.median(g):.3f}, bad {np.median(b):.3f}")

    cpath = P(a.checker)
    if os.path.exists(cpath):
        ck = [json.loads(l) for l in open(cpath, encoding="utf-8")]
        ck = [r for r in ck if r["checker"].startswith("meaning_") and r.get("tr")]
        if ck:
            X = enc([r["en"] for r in ck]) * enc([r["tr"] for r in ck])
            for r, x in zip(ck, X.sum(1)):
                r["cos_x"] = float(x)
            L += ["", "## 2. Against injected errors (independent ground truth, offline/test_checkers.py)", "",
                  "Clean translations vs the same translations with one injected error. cos_x only (the mutated texts "
                  "have no back-translation). For comparison: share flagged by the rule checks and by the LLM meaning "
                  "check (major).", "",
                  "| lang | error injected | n | cos_x AUC | median cos_x drop | rule checks flag | LLM check flags major |",
                  "|---|---|---|---|---|---|---|"]
            by = collections.defaultdict(list)
            for r in ck:
                by[(r["lang"], r["mutation"])].append(r)
            for lang in ("km", "lo", "vi"):
                clean = {r["id"]: r["cos_x"] for r in by[(lang, "clean")]}
                for mu in sorted({k[1] for k in by if k[0] == lang} - {"clean"}):
                    xs = by[(lang, mu)]
                    drop = [clean[r["id"]] - r["cos_x"] for r in xs if r["id"] in clean]
                    L.append(f"| {lang} | {mu} | {len(xs)} | {auc([r['cos_x'] for r in xs], list(clean.values())):.3f} | "
                             f"{np.median(drop):.4f} | {100 * np.mean([r['rule_flagged'] for r in xs]):.0f}% | "
                             f"{100 * np.mean([r['flagged'] for r in xs]):.0f}% |")
    open(os.path.join(D, "cosine.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
