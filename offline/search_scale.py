#!/usr/bin/env python
"""What happens to search when the bank grows? The chosen method on the old bank vs the expanded bank, same queries.
    <emb python> offline/search_scale.py [--qa out/offline/qa_bank.expanded.jsonl] [--langs en,km,lo,vi]
        -> out/offline/search_scale/scale.json, scale.md

Everything is held fixed except the bank:
  - queries: the leakage-free test set of out/offline/search/split.json (held-out paraphrases of in-bank items in
    every language, NLLB wordings, the 20% of items held out as NEW questions, the 57 negatives), even sections;
  - the held-out items stay out of the bank (their paraphrase / question is still the query); the expansion items
    (offline/expand_bank.py) are added in full;
  - method = split-ft-all + rerank: base BGE-M3 picks the section, ft-all (NOT retrained on the new items) ranks
    inside it, bge-reranker-v2-m3 (question + answer) on the top 5; weights, rho and the auto-section rule are the
    ones tuned on the old bank (results.base.json / results.split-ft-all.json);
  - flow = suggestion-only (offline/search_flow.py, without the off-topic gate): section taken when its margin
    >= delta_s, else the health worker picks among the top 3; then 3 suggestions with different answers.
A query counts as right if a suggestion is its own item or any item whose English answer means the same (BGE-M3
cosine >= 0.90): a new item that answers a NEW question counts as coverage.
Biases (both make the expanded bank look WORSE, not better): the expansion prompt listed the pool's questions
(including the held-out NEW items) as "do not ask again", and its duplicate filter dropped new items that matched any
pool wording with the same answer, held-out paraphrases included.
"""
import argparse, json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD_D = os.path.join(ROOT, "out", "offline", "search")
NEW_D = os.path.join(ROOT, "out", "offline", "search_scale")
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--qa", default=os.path.join(ROOT, "out", "offline", "qa_bank.expanded.jsonl"))
ap.add_argument("--langs", default="en,km,lo,vi")
ap.add_argument("--out", default=NEW_D)
A = ap.parse_args()
os.makedirs(A.out, exist_ok=True)
os.environ["SEARCH_DIR"], os.environ["SEARCH_QA"] = A.out, A.qa          # read by search_eval at import
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import search as SR  # noqa: E402
import search_eval as SE  # noqa: E402

D = A.out


def prepare():
    """split.json (old split + the new items, all in the bank), nllb.json, the ft-all model, the old tuned params."""
    old = json.load(open(os.path.join(OLD_D, "split.json"), encoding="utf-8"))
    qa = SE.rj(A.qa)
    new = [r for r in qa if r["qa_id"] not in old["items"]]
    for r in new:
        old["items"][r["qa_id"]] = {"chunk": r["chunk_id"], "section": int(r["chunk_id"][1:3]), "pool": True, "hold": None}
    SE.wj(os.path.join(D, "split.json"), old)
    for f in ("nllb.json", "results.base.json", "results.ft-all.json", "results.split-ft-all.json"):
        shutil.copy(os.path.join(OLD_D, f), os.path.join(D, f))
    link = os.path.join(D, "model.ft-all")
    if not os.path.exists(link):
        os.symlink(os.path.join(OLD_D, "model.ft-all"), link)
    SE.log(f"prepare: {len(qa)} items in the bank file, {len(new)} added to the old split")
    return len(new)


def flow(evb, evf, l, rb, rs):
    """Suggestion-only flow with fixed params -> per query arrays."""
    b, f = evb, evf
    pb, ps = rb[l]["norerank"]["params"], rs[l]["rerank_qa"]["params"]
    SSb = b.idx.section_scores(b.S(pb["w"], pb["beta"], pb["gamma"]), b.parts()[3], pb["lam"])
    Sf = f.S(ps["w"], ps["beta"], ps["gamma"])
    rho, delta_s = ps["rho"], ps["delta_s"]
    rank = np.argsort(-SSb, axis=1)
    srt = np.take_along_axis(SSb, rank[:, :2], 1)
    top_sec, margin = b.idx.secs[rank[:, 0]], srt[:, 0] - srt[:, 1]
    in3 = (b.idx.secs[rank[:, :3]] == f.tsec[:, None]).any(1)
    chosen = np.where(margin >= delta_s, top_sec, np.where(in3, f.tsec, -1))
    n = len(Sf)
    hit = np.zeros((n, 3), bool)
    true_hit = np.zeros((n, 3), bool)                       # true section given (section step taken out)
    for k in range(n):
        for sec, store in ((chosen[k], hit), (f.tsec[k], true_hit)):
            if sec < 0:
                continue
            row = Sf[k].copy()
            o, _, _ = SR.in_section_ranking(row, f.idx, sec, f.idx.groups, k=SR.RERANK_K)
            for j in o:
                row[j] += rho * f.rr.get((k, int(j)), 0.0)
            o, _, _ = SR.in_section_ranking(row, f.idx, sec, f.idx.groups)
            for p, j in enumerate(SR.distinct_top(o, f.idx.groups, 3)):
                store[k, p] = f.right(k, j)
    # coverage: does the bank hold ANY right answer for the query (NEW questions: an equivalent item)?
    own = np.array([tid is not None and tid in f._idset for tid in f.tid])
    eqh = np.concatenate([((f.teq[s:s + 2048] @ f.eq_items.T) >= SR.ANS_EQ).any(1) for s in range(0, n, 2048)])
    covered = own | (eqh & np.array([tid is not None for tid in f.tid]))
    return {"top_sec": top_sec, "in3": in3, "chosen": chosen, "hit": hit, "true_hit": true_hit, "covered": covered}


def metrics(f, x):
    out = {}
    for kd in ("in_bank", "in_bank_nllb", "new_sealion", "new_nllb"):
        m = (f.kind == kd) & (f.half == "test")
        nn = max(1, m.sum())
        out[kd] = {"n": int(m.sum()),
                   "section@1": float((x["top_sec"][m] == f.tsec[m]).mean()), "section@3": float(x["in3"][m].mean()),
                   "answer@1_true_section": float(x["true_hit"][m, 0].mean()),
                   "answer_in3_true_section": float(x["true_hit"][m].any(1).mean()),
                   "flow_right_at_1": float((m & (x["chosen"] >= 0) & x["hit"][:, 0]).sum() / nn),
                   "flow_right_in_3": float((m & (x["chosen"] >= 0) & x["hit"].any(1)).sum() / nn),
                   "bank_has_answer": float(x["covered"][m].mean())}
    return out


def run_bank(d, langs, rb, rs):
    """Load base + ft-all evals from directory d (SEARCH_DIR switched), run the flow per language."""
    import pickle
    SE.D = d
    SE.QA = os.path.join(ROOT, "out", "offline", "qa_bank.clean.jsonl") if d == OLD_D else A.qa
    evb, _ = SE.load_eval("base")
    evf, _ = SE.load_eval("ft-all")
    rr = pickle.load(open(os.path.join(d, "rerank.ft-all.pkl"), "rb"))
    res = {}
    for l in langs:
        evf[l].rr = rr[l]["qa"]
        evf[l]._idset = set(evf[l].idx.ids)
        res[l] = {"bank_items": len(evf[l].idx.ids), **metrics(evf[l], flow(evb[l], evf[l], l, rb, rs))}
        SE.log(f"{os.path.basename(d)} {l}: " + " | ".join(
            f"{kd} flow-in-3 {v['flow_right_in_3']:.3f} @1 {v['flow_right_at_1']:.3f}" for kd, v in res[l].items() if kd != "bank_items"))
        evb[l] = evf[l] = None
    return res


def main():
    langs = A.langs.split(",")
    n_new = prepare()
    SE.stage_answers()
    for name in ("base", "ft-all"):
        SE.stage_embed(name)
    if not os.path.exists(os.path.join(D, "rerank.ft-all.pkl")):
        SE.stage_rerank("ft-all")
    rb = json.load(open(os.path.join(OLD_D, "results.base.json")))
    rs = json.load(open(os.path.join(OLD_D, "results.split-ft-all.json")))
    out = {"added_items": n_new, "old": run_bank(OLD_D, langs, rb, rs), "expanded": run_bank(D, langs, rb, rs)}
    json.dump(out, open(os.path.join(D, "scale.json"), "w"), indent=1)
    rows = [("in_bank", "in-bank (SEA-LION wording)"), ("in_bank_nllb", "in-bank (NLLB wording)"),
            ("new_sealion", "NEW (SEA-LION wording)"), ("new_nllb", "NEW (NLLB wording)")]
    cols = [("bank_has_answer", "bank has an answer"), ("section@1", "section @1"), ("section@3", "section in top 3"),
            ("answer@1_true_section", "answer @1 (true section)"), ("flow_right_at_1", "flow: right at #1"),
            ("flow_right_in_3", "flow: right in 3 suggestions")]
    lines = ["# Scaling the bank: old vs expanded, same queries", "", __doc__.split("\n", 3)[3].strip(), "",
             f"Items added: {n_new}. Test half (even sections), percent, old -> expanded.", ""]
    for l in langs:
        o, e = out["old"][l], out["expanded"][l]
        lines += [f"## {l} (bank {o['bank_items']} -> {e['bank_items']} items)", "",
                  "| queries | " + " | ".join(c for _, c in cols) + " |", "|---" * (len(cols) + 1) + "|"]
        for kd, name in rows:
            lines.append(f"| {name} (n={o[kd]['n']}) | " + " | ".join(
                f"{100 * o[kd][c]:.1f} -> {100 * e[kd][c]:.1f}" for c, _ in cols) + " |")
        lines.append("")
    open(os.path.join(D, "scale.md"), "w").write("\n".join(lines) + "\n")
    SE.log("wrote scale.md")


if __name__ == "__main__":
    main()
