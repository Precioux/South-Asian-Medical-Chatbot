#!/usr/bin/env python
"""Can the reranker do more? Experiments under the app's success metric, after search_eval.py (split-ft-all).
    <emb python> offline/rerank_experiments.py [--finetune]   -> out/offline/search/rerank_experiments.md / .json

Where the misses are (split-ft-all + rerank, 2026-12-10): mostly the SECTION (km NLLB-worded queries: 15% wrong
section vs 8% right section but answer not in the 3 questions), and the reranker never touches the section choice.
Variants (every weight tuned on odd sections, reported on even sections, same queries as search_eval.py):
  current      in-section rerank of the top K=5 items, rho as tuned by search_eval.py
  K            in-section rerank of the top K = 5 / 10 / 20 items
  section      the reranker also re-scores sections: candidates = top 6 base sections, the top 3 items of each
               (ft-all); section score = base section score + rho_s * best reranker score among them
  finetuned    (--finetune) bge-reranker-v2-m3 fine-tuned on the bank, ODD sections only (anchors = stored
               paraphrases / alt questions in 4 languages, held-out wordings excluded; positive = the item's question
               + answer; negatives = 3 items of the same section with a different answer), 1 epoch; even sections
               are unseen, as for ft-odd.
Success: bank holds the answer (in_bank kinds) -> true section among the 3 AND a right answer among the 3 questions;
it does not (NEW kinds) -> true section among the 3 (or a right answer shown). Tuning objective: mean success over
the 4 query kinds on the odd sections.
"""
import argparse, json, os, random, sys, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search_eval as SE  # noqa: E402
import search as SR  # noqa: E402

KINDS = ("in_bank", "in_bank_nllb", "new_sealion", "new_nllb")
N_SEC, M_ITEMS, KS = 6, 3, (5, 10, 20)
GRID_RS = [0.0, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0]


def candidates(l, b, f, pb, pf):
    SSb = b.idx.section_scores(b.S(pb["w"], pb["beta"], pb["gamma"]), b.parts()[3], pb["lam"])
    S = f.S(pf["w"], pf["beta"], pf["gamma"])
    secs = f.idx.secs
    ks = [k for k in range(len(S)) if f.kind[k] in KINDS]
    topsec, sec_items, true_items, pairs = {}, {}, {}, set()
    for k in ks:
        ts = np.argsort(-SSb[k])[:N_SEC]
        topsec[k] = ts
        for si in ts:
            o, _, _ = SR.in_section_ranking(S[k], f.idx, secs[si], f.idx.groups, k=M_ITEMS)
            sec_items[(k, int(si))] = [int(j) for j in o]
            pairs |= {(k, int(j)) for j in o}
        o, _, _ = SR.in_section_ranking(S[k], f.idx, f.tsec[k], f.idx.groups, k=max(KS))
        true_items[k] = [int(j) for j in o]
        pairs |= {(k, int(j)) for j in o}
    return SSb, S, ks, topsec, sec_items, true_items, sorted(pairs)


def ce_scores(ce, f, qa, l, pairs):
    import torch
    text = lambda j: (qa[f.idx.ids[j]]["question"].get(l, qa[f.idx.ids[j]]["question"]["en"]) + "\n"
                      + qa[f.idx.ids[j]]["answer"].get(l, qa[f.idx.ids[j]]["answer"]["en"]))
    sc = ce.predict([(f.qs[k][2], text(j)) for k, j in pairs], batch_size=256, activation_fn=torch.nn.Sigmoid(),
                    show_progress_bar=False)
    return {kj: float(s) for kj, s in zip(pairs, sc)}


def evaluate(f, SSb, S, ks, topsec, sec_items, true_items, R):
    """-> {(rho_s, K, rho): {half: {kind: success}}}"""
    secs = f.idx.secs
    sec_index = {s: i for i, s in enumerate(secs)}
    in3 = {}
    for rs in GRID_RS:
        v = np.zeros(len(S), bool)
        for k in ks:
            ts = topsec[k]
            sc = [SSb[k, si] + rs * max(R.get((k, j), 0.0) for j in sec_items[(k, int(si))]) if sec_items[(k, int(si))]
                  else SSb[k, si] for si in ts]
            top3 = [ts[i] for i in np.argsort(-np.array(sc))[:3]]
            v[k] = sec_index.get(f.tsec[k], -1) in top3
        in3[rs] = v
    right = {}
    for K in KS:
        for rho in SE.GRID_RHO:
            v = np.zeros(len(S), bool)
            for k in ks:
                row = S[k].copy()
                for j in true_items[k][:K]:
                    row[j] += rho * R.get((k, j), 0.0)
                o, _, _ = SR.in_section_ranking(row, f.idx, f.tsec[k], f.idx.groups)
                v[k] = any(f.right(k, j) for j in SR.distinct_top(o, f.idx.groups, 3))
            right[(K, rho)] = v
    out = {}
    for rs, v3 in in3.items():
        for (K, rho), vr in right.items():
            succ = np.where(np.char.startswith(f.kind.astype(str), "in_bank"), v3 & vr, v3 | vr)
            out[(rs, K, rho)] = {h: {kd: float(succ[(f.kind == kd) & (f.half == h)].mean()) for kd in KINDS}
                                 for h in ("tune", "test")}
    return out


def pick(res, keys):
    best = max(keys, key=lambda c: np.mean(list(res[c]["tune"].values())))
    return best, res[best]["test"]


def finetune(qa, sp, seed=0, epochs=1, bs=32, lr=2e-5):
    """bge-reranker-v2-m3 fine-tuned on odd-section items only. Plain torch loop (BCE on the logit)."""
    import torch
    from sentence_transformers import CrossEncoder
    out_dir = os.path.join(SE.D, "reranker.ft-odd")
    if os.path.isdir(out_dir):
        return CrossEncoder(out_dir, device="cuda", max_length=384)
    rnd = random.Random(seed)
    ce = CrossEncoder(SE.RERANKER, cache_folder=SE.OWN_CACHE, device="cuda", max_length=384)
    items = {q: it for q, it in sp["items"].items() if it["pool"] and it["section"] % 2 == 1}
    by_sec = {}
    for q, it in items.items():
        by_sec.setdefault(it["section"], []).append(q)
    data = []
    for q, it in items.items():
        r = qa[q]
        others = [o for o in by_sec[it["section"]] if qa[o]["answer"]["en"] != r["answer"]["en"]]
        for l in SE.LANGS:
            if l not in r["question"]:
                continue
            skip = SE.held_out_strings(r, it).get(l)
            anchors = [t for t in SR.item_strings(r, l, skip=(skip,)) if t != r["question"][l]]
            pos = r["question"][l] + "\n" + r["answer"].get(l, r["answer"]["en"])
            for a in anchors:
                data.append((a, pos, 1.0))
                for o in rnd.sample(others, min(3, len(others))):
                    ro = qa[o]
                    data.append((a, ro["question"].get(l, ro["question"]["en"]) + "\n" + ro["answer"].get(l, ro["answer"]["en"]), 0.0))
    rnd.shuffle(data)
    SE.log(f"reranker fine-tune: {len(data)} pairs from {len(items)} odd-section items")
    model, tok = ce.model, ce.tokenizer
    model.train()
    opt = torch.optim.AdamW(model.parameters(), lr=lr)
    steps = epochs * (len(data) // bs)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / (0.1 * steps)) * max(0.0, 1 - s / steps))
    lossf = torch.nn.BCEWithLogitsLoss()
    t0 = time.time()
    for ep in range(epochs):
        for s in range(0, len(data) - bs + 1, bs):
            b = data[s:s + bs]
            enc = tok([x[0] for x in b], [x[1] for x in b], padding=True, truncation=True, max_length=384,
                      return_tensors="pt").to("cuda")
            with torch.autocast("cuda", dtype=torch.bfloat16):
                logit = model(**enc).logits.view(-1)
            loss = lossf(logit.float(), torch.tensor([x[2] for x in b], device="cuda"))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step(); sched.step(); opt.zero_grad()
            if (s // bs) % 500 == 0:
                SE.log(f"  step {s // bs}/{steps} loss {loss.item():.4f} ({time.time() - t0:.0f}s)")
    model.eval()
    ce.save(out_dir)
    return CrossEncoder(out_dir, device="cuda", max_length=384)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--finetune", action="store_true")
    a = ap.parse_args()
    import torch
    from sentence_transformers import CrossEncoder
    rb = json.load(open(os.path.join(SE.D, "results.base.json")))
    rf = json.load(open(os.path.join(SE.D, "results.split-ft-all.json")))
    evb, _ = SE.load_eval("base")
    evf, qa = SE.load_eval("ft-all")
    sp = SE.lj("split.json")
    rerankers = {"bge-reranker": CrossEncoder(SE.RERANKER, cache_folder=SE.OWN_CACHE, device="cuda", max_length=384,
                                              model_kwargs={"dtype": torch.float16})}
    if a.finetune:
        rerankers["bge-reranker ft-odd"] = finetune(qa, sp)
    report, summary = {}, {}
    for l in SE.LANGS:
        b, f = evb[l], evf[l]
        pb, pf = rb[l]["norerank"]["params"], rf[l]["rerank_qa"]["params"]
        SSb, S, ks, topsec, sec_items, true_items, pairs = candidates(l, b, f, pb, pf)
        evb[l] = None
        SE.log(f"{l}: {len(ks)} queries, {len(pairs)} reranker pairs")
        for name, ce in rerankers.items():
            R = ce_scores(ce, f, qa, l, pairs)
            res = evaluate(f, SSb, S, ks, topsec, sec_items, true_items, R)
            allk = list(res)
            rows = {
                "no rerank": (c := (0.0, 5, 0.0), res[c]["test"]),
                "current (K=5, tuned rho, no section rerank)": pick(res, [x for x in allk if x[0] == 0.0 and x[1] == 5]),
                "K=10": pick(res, [x for x in allk if x[0] == 0.0 and x[1] == 10]),
                "K=20": pick(res, [x for x in allk if x[0] == 0.0 and x[1] == 20]),
                "section rerank, K=5": pick(res, [x for x in allk if x[1] == 5]),
                "section rerank, best K": pick(res, allk),
            }
            report[(l, name)] = {k: {"params": {"rho_s": v[0][0], "K": v[0][1], "rho": v[0][2]}, "test": v[1]}
                                 for k, v in rows.items()}
            SE.log(f"{l} {name}: " + "; ".join(f"{k} {np.mean(list(v[1].values())):.3f}" for k, v in rows.items()))
        evf[l] = None
    json.dump({f"{l}|{n}": v for (l, n), v in report.items()}, open(os.path.join(SE.D, "rerank_experiments.json"), "w"), indent=1)
    L = ["# Reranker experiments (app success metric)", "",
         "Split mode (base sections, ft-all inside). Success: bank holds the answer -> true section among the 3 AND a "
         "right answer among the 3 questions; it does not (NEW) -> true section among the 3. Even sections; every "
         "weight tuned on odd sections (mean success over the 4 kinds). `section rerank`: the reranker re-scores the "
         f"top {N_SEC} base sections from their top {M_ITEMS} items. `ft-odd` reranker: fine-tuned on odd-section items "
         "only, so the even sections it is tested on are unseen.", "",
         "| lang | reranker | variant | params (rho_s, K, rho) | in_bank | in_bank_nllb | new_sealion | new_nllb | mean |",
         "|---|---|---|---|---|---|---|---|---|"]
    for (l, n), rows in report.items():
        for v, x in rows.items():
            t = x["test"]
            L.append(f"| {l} | {n} | {v} | {x['params']['rho_s']}, {x['params']['K']}, {x['params']['rho']} | "
                     + " | ".join(f"{t[k]:.3f}" for k in KINDS) + f" | {np.mean(list(t.values())):.3f} |")
    open(os.path.join(SE.D, "rerank_experiments.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
