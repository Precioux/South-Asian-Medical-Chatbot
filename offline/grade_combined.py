#!/usr/bin/env python
"""Expert validation: grade the 3 shown answers TOGETHER (user rule 2026-12-10: "count it as success if the health
worker sees all 3"; e.g. a regimen split into 3 stored items: timing, loading dose, infusion).
    <medbot python> offline/grade_combined.py --quant fp8      (after judge_expert.py; optional expert_sections.py)
 -> out/offline/validation/combined.json, combined.md

For every query whose 3 shown answers contain no single `full` answer, SEA-LION grades the three answers as one text
with the same rubric as judge_expert.py. Success = true section among the 3 AND (a single `full` answer shown, OR the 3
shown answers together `full`, OR the bank holds no full answer for the question). Reported for v1, v2 and the
hierarchical section variant (out/offline/validation/sections.<variant>.json from offline/expert_sections.py).
"""
import argparse, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from expert_common import D, ROOT, expert_questions, rj, wj  # noqa: E402
from judge_expert import SYSTEM, SCHEMA  # noqa: E402

SYSTEM_C = SYSTEM.replace("a stored answer that the system showed", "the stored answers that the system showed "
                          "together (the health worker sees all of them)").replace("the stored answer", "the stored answers taken together")
VARIANT = "sec-tuned_plus_chunk-ce"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quant", default=None)
    a = ap.parse_args()
    qs = {q["id"]: q for q in expert_questions()}
    V = {(p["id"], p["answer"]): p["verdict"] for p in rj("judged.json")["pairs"]}
    rets = {t: rj(f"retrieved.{t}.json") for t in ("v2", "v1")}
    key = lambda r: (r["id"], tuple(s["answer"] for s in r.get("shown", [])))
    cache = {(c["id"], tuple(c["answers"])): c for c in (rj("combined.json") or {"sets": []})["sets"]}
    todo = sorted({key(r) for ret in rets.values() for r in ret["results"]
                   if r.get("shown") and not any(V.get((r["id"], s["answer"])) == "full" for s in r["shown"])} - set(cache))
    if todo:
        os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")
        from translate_chunks import Model
        from pipeline.common import env
        m = Model(os.path.join(env("models_dir"), "Gemma-SEA-LION-v4-27B-IT"), 4096, quant=a.quant)
        users = [f"Question: {qs[i]['en']}\nExpected answer: {qs[i]['expected_en']}\nStored answers shown together:\n"
                 + "\n".join(f"{k + 1}. {t}" for k, t in enumerate(ans)) for i, ans in todo]
        for (i, ans), (o,) in zip(todo, m.gen_json(SYSTEM_C, users, SCHEMA, 300)):
            cache[(i, ans)] = {"id": i, "answers": list(ans), "verdict": (o or {}).get("verdict", "invalid"),
                               "reason": (o or {}).get("reason", "")}
    wj("combined.json", {"sets": list(cache.values())})
    C = {k: v["verdict"] for k, v in cache.items()}
    L = ["# Expert validation with the 3 shown answers graded together", "",
         "Success = true section among the 3 AND (a single shown answer `full`, OR the 3 shown answers together "
         "`full`, OR the bank holds no full answer). Section step: v1 / v2 = base section score; v2 hierarchical = "
         "section stage tuned for section@3 + reranker on the top 20 chunks.", "",
         "| setup | original EN | expert KM | EN rewordings | SEA-LION km/lo/vi | all |", "|---|---|---|---|---|---|"]
    groups = [lambda q: q["kind"] == "original", lambda q: q["kind"] == "original_expert_km",
              lambda q: q["lang"] == "en" and q["kind"].startswith("reword"), lambda q: q["kind"].endswith("_sealion"),
              lambda q: True]
    out = {}
    for name, t, sec_file in (("v1", "v1", None), ("v2", "v2", None), ("v2 hierarchical", "v2", f"sections.{VARIANT}.json")):
        ret = rets[t]
        bank = [json.loads(l) for l in open(os.path.join(ROOT, ret["bank"]), encoding="utf-8")]
        ans_bank = {r["answer"]["en"] for r in bank}
        cov = {p for (p, a_), v in V.items() if v == "full" and a_ in ans_bank}
        t3 = json.load(open(os.path.join(D, sec_file))) if sec_file else None
        cells, fails, okd = [], [], {}
        for gi, g in enumerate(groups):
            n = ok = 0
            for i, r in enumerate(ret["results"]):
                if not g(r):
                    continue
                s3 = (r["true_section"] in t3[str(i)]) if t3 else r["section_in_3"]
                single = any(V.get((r["id"], s["answer"])) == "full" for s in r.get("shown", []))
                comb = C.get(key(r)) == "full"
                good = s3 and (single or comb or r["id"] not in cov)
                n += 1; ok += good
                if gi in (0, 1) and not good:
                    fails.append(("EN" if gi == 0 else "KM") + ":Q" + r["id"])
            cells.append(f"{ok}/{n} ({100 * ok / n:.0f}%)")
            okd[gi] = (ok, n)
        out[name] = {"cells": cells, "fails": fails}
        L.append(f"| {name} | " + " | ".join(cells) + " |")
    L += [""] + [f"- {k} failures on the original questions: {' '.join(v['fails']) or 'none'}" for k, v in out.items()]
    L += ["", "## Sets graded together", ""]
    for c in cache.values():
        L.append(f"- Q{c['id']} **{c['verdict']}**: " + " | ".join(c["answers"]) + f" ({c['reason']})")
    open(os.path.join(D, "combined.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[:12]))
    json.dump(out, open(os.path.join(D, "combined_summary.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
