#!/usr/bin/env python
"""Expert validation, scoring part: is a shown stored answer a correct answer to the expert question?
    <medbot python> offline/judge_expert.py --quant fp8   (after validate_expert.py)
 -> out/offline/validation/judged.json, report.md

TEST SET ONLY (offline/expert_common.py). SEA-LION compares each distinct (expert question, stored answer) pair with
the expert's expected answer: full = every required clinical element (drug, dose, threshold, criteria, timing) of the
expected answer is in the stored answer and nothing contradicts it; partial = right topic, some required element
missing; no = wrong, different question, or a contradicting number / comparator. Scoring rule of the sheet: "accept
equivalent wording only when all required clinical elements, doses and thresholds are present" -> only `full` counts
as right. The verdicts are an LLM's: the report lists every pair so a clinician can overrule them.
"""
import argparse, collections, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from expert_common import D, LANGS, ROOT, expert_questions, rj, wj  # noqa: E402

SYSTEM = """You grade a medical question-answering system against an expert answer key. You get a question, the \
expert's expected answer, and a stored answer that the system showed. Judge only the stored answer's content, not its \
style or length:
- "full": every required clinical element of the expected answer (drug, dose, route, timing, threshold with its \
comparator, every listed criterion or component) is in the stored answer, and nothing in it contradicts the expected \
answer. Extra correct detail is fine.
- "partial": the stored answer is about the same thing but misses at least one required element.
- "no": it answers a different question, or a number, comparator, drug or criterion contradicts the expected answer.
Give a short reason."""
SCHEMA = {"type": "object", "required": ["verdict"], "properties": {
    "verdict": {"type": "string", "enum": ["full", "partial", "no"]}, "reason": {"type": "string"}}}


def kind_group(k):
    k = k.replace("_nllb", "").replace("_sealion", "")
    return "original" if k.startswith("original") else "rewording"


def score(ret, V, cov):
    """per (lang, kind group): n, section in 3, success, full answer among the 3 shown.
    success: the bank holds a full answer (cov) -> section in 3 AND a 'full' answer among the 3 shown;
             it does not -> section in 3 (the section page is the right outcome)."""
    import collections
    agg = collections.defaultdict(lambda: [0, 0, 0, 0])
    perq = collections.defaultdict(lambda: [0, 0])
    for r in ret["results"]:
        v = [V.get((r["id"], t["answer"])) for t in r.get("shown", [])]
        ok = r["section_in_3"] and ("full" in v or not cov[r["id"]])
        for key in ((r["lang"], kind_group(r["kind"])), (r["lang"], "all"), ("all", "all")):
            s = agg[key]
            s[0] += 1; s[1] += r["section_in_3"]; s[2] += ok; s[3] += "full" in v
        perq[r["id"]][0] += 1; perq[r["id"]][1] += ok
    return agg, perq


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quant", default=None)
    ap.add_argument("--tags", default="v2", help="comma list: retrieved.<tag>.json files to judge (e.g. v2,v1)")
    a = ap.parse_args()
    tags = a.tags.split(",")
    rets = {t: rj(f"retrieved.{t}.json") for t in tags}
    qs = {q["id"]: q for q in expert_questions()}
    pairs = {(r["id"], t["answer"]) for ret in rets.values() for r in ret["results"] for t in r.get("shown", [])}
    # coverage: every stored item of the question's true section is graded too -> does the bank hold a full answer at
    # all? (separates "missing from the bank" from "not found by search")
    sec_items = {}
    for t, ret in rets.items():
        bank = [json.loads(l) for l in open(os.path.join(ROOT, ret["bank"]), encoding="utf-8")]
        for i, (sec, _) in ret["true_sections"].items():
            sec_items[(t, i)] = sorted({r["answer"]["en"] for r in bank if int(r["chunk_id"][1:3]) == sec})
            pairs |= {(i, ans) for ans in sec_items[(t, i)]}
    pairs = sorted(pairs)
    cache = {(p["id"], p["answer"]): p for p in (rj("judged.json") or {"pairs": []})["pairs"]}
    todo = [p for p in pairs if p not in cache]
    if todo:
        os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")
        from translate_chunks import Model
        from pipeline.common import env
        m = Model(os.path.join(env("models_dir"), "Gemma-SEA-LION-v4-27B-IT"), 4096, quant=a.quant)
        users = [f"Question: {qs[i]['en']}\nExpected answer: {qs[i]['expected_en']}\nStored answer: {ans}" for i, ans in todo]
        for (i, ans), (o,) in zip(todo, m.gen_json(SYSTEM, users, SCHEMA, 300)):
            cache[(i, ans)] = {"id": i, "answer": ans, "verdict": (o or {}).get("verdict", "invalid"),
                               "reason": (o or {}).get("reason", "")}
    wj("judged.json", {"pairs": list(cache.values())})
    V = {k: v["verdict"] for k, v in cache.items()}
    cov = {t: {i: any(V.get((i, a)) == "full" for a in sec_items[(t, i)]) for i in qs} for t in tags}
    S = {t: score(rets[t], V, cov[t]) for t in tags}
    L = ["# Expert validation (Medicine Part 1, 20 questions)", "",
         "App design: base BGE-M3 shows 3 sections, the health worker picks the true one if it is there, inside it the "
         "3 stored questions with different answers after rerank (ft-all + bge-reranker, weights tuned on odd sections "
         "of the bank) are shown, then \"None of these\" -> the section page. **Success: if the bank holds a fully correct "
         "answer (any item of the true section graded `full`), the true section is among the 3 AND a `full` answer is "
         "among the 3 questions; if it does not, the true section is among the 3.** "
         "Grades by SEA-LION against the expert answer key (`full` = every required element, nothing contradicting). "
         "Queries: original English, the expert's Khmer, 5 Llama-3.1-8B rewordings per question, NLLB translations "
         "into km/lo/vi of all of them. No off-topic gate here.", "",
         "Banks: " + "; ".join(f"`{t}` = `{rets[t]['bank']}` ({rets[t]['n_items']} items)" for t in tags), "",
         "| lang | queries | n | " + " | ".join(f"section in 3 ({t}) | success ({t})" for t in tags) + " |",
         "|---|---|---|" + "---|---|" * len(tags)]
    keys = sorted(S[tags[0]][0], key=lambda k: (["en", "km", "lo", "vi", "all"].index(k[0]), k[1]))
    for k in keys:
        n = S[tags[0]][0][k][0]
        cells = []
        for t in tags:
            x = S[t][0].get(k, [0, 0, 0, 0])
            cells += [f"{100 * x[1] / max(1, x[0]):.0f}%", f"{100 * x[2] / max(1, x[0]):.0f}%"]
        L.append(f"| {k[0]} | {k[1]} | {n} | " + " | ".join(cells) + " |")
    L += ["", "## Is the answer in the bank at all? (every item of the true section graded)", ""]
    for t in tags:
        c = [i for i in qs if cov[t][i]]
        x = [r for r in rets[t]["results"] if r["id"] in c]
        hit = sum(1 for r in x if r["section_in_3"] and "full" in [V.get((r["id"], s["answer"])) for s in r.get("shown", [])])
        L.append(f"- `{t}`: a fully correct stored answer exists for **{len(c)}/{len(qs)}** expert questions; for those, "
                 f"right in 3 = {100 * hit / max(1, len(x)):.0f}% of their {len(x)} queries (search quality when the "
                 "answer is there).")
    L += ["", "## Per question: success over all its queries (answer in bank: yes/no)", "",
          "| id | true section | question | " + " | ".join(tags) + " |", "|---|---|---|" + "---|" * len(tags)]
    ts = rets[tags[0]]["true_sections"]
    for i, q in qs.items():
        L.append(f"| {i} | {ts[i][1]} | {q['en'][:70]} | " + " | ".join(f"{S[t][1][i][1]}/{S[t][1][i][0]} ({'yes' if cov[t][i] else 'no'})" for t in tags) + " |")
    L += ["", "## Grades (for clinician review)", ""]
    for i, q in qs.items():
        L += [f"### {i}. {q['en']}", f"Expected: {q['expected_en']}", ""]
        shown = {s["answer"] for ret in rets.values() for r in ret["results"] if r["id"] == i for s in r.get("shown", [])}
        L += [f"- **{p['verdict']}**{'' if p['answer'] in shown else ' (not shown)'}: {p['answer']} ({p['reason']})"
              for p in cache.values() if p["id"] == i and (p["answer"] in shown or p["verdict"] == "full")]
        L.append("")
    open(os.path.join(D, "report.md"), "w", encoding="utf-8").write("\n".join(L))
    print("\n".join(L[:8 + len(keys)]))


if __name__ == "__main__":
    main()
