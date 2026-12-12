#!/usr/bin/env python
"""Grade what the expert queries were shown (expert_search.py) against the expert answer key, with SEA-LION.

  full     every required clinical element of the expected answer (drug, dose, route, timing, threshold with its
           comparator, every criterion) is there and nothing contradicts it
  partial  about the same thing but something required is missing
  no       a different question, or a contradicting number, comparator, drug or criterion
Each shown answer is graded alone. When none of the 3 is `full`, the 3 are also graded together, because the health
worker sees all of them (a regimen can be stored as 3 items: timing, loading dose, infusion). Every item of the true
section is graded too, to tell "not in the bank" from "not found".

Success: the true section is among the 3 shown AND (a shown answer is `full`, alone or together, OR the bank holds no
`full` answer, in which case "None of these" opens the right section page). The grades are an LLM's: report.md lists
them for clinician review.

    <vLLM python> -m offline.validation.expert_grade --quant fp8     -> out/offline/validation/grades.json, grades_together.json, report.md
"""
import argparse, collections, os

from offline.common import LLM, OUT, QA, read_json, read_jsonl, section_of, write_json, write_text
from offline.validation.expert_queries import expert_questions

D = os.path.join(OUT, "validation")
SYSTEM = """You grade a medical question-answering system against an expert answer key. You get a question, the \
expert's expected answer, and a stored answer that the system showed. Judge only the stored answer's content, not its \
style or length:
- "full": every required clinical element of the expected answer (drug, dose, route, timing, threshold with its \
comparator, every listed criterion or component) is in the stored answer, and nothing in it contradicts the expected \
answer. Extra correct detail is fine.
- "partial": the stored answer is about the same thing but misses at least one required element.
- "no": it answers a different question, or a number, comparator, drug or criterion contradicts the expected answer.
Give a short reason."""
SYSTEM_TOGETHER = SYSTEM.replace("a stored answer that the system showed", "the stored answers that the system showed "
                                 "together (the health worker sees all of them)").replace("the stored answer", "the stored answers taken together")
SCHEMA = {"type": "object", "required": ["verdict"], "properties": {
    "verdict": {"type": "string", "enum": ["full", "partial", "no"]}, "reason": {"type": "string"}}}
GROUPS = [("original English", lambda q: q["kind"] == "original"),
          ("expert Khmer", lambda q: q["kind"] == "original_expert_km"),
          ("English rewordings", lambda q: q["lang"] == "en" and q["kind"].startswith("reword")),
          ("SEA-LION km/lo/vi", lambda q: q["kind"].endswith("_sealion")),
          ("all", lambda q: True)]


def grade(cache_path, key, jobs, system, quant, model):
    """jobs: {cache key: user prompt}; graded once, cached in cache_path."""
    cache = {key(x): x for x in read_json(cache_path, [])}
    todo = [k for k in jobs if k not in cache]
    if todo:
        model = model or LLM(max_len=4096, quant=quant)
        for k, (o,) in zip(todo, model.gen_json(system, [jobs[k] for k in todo], SCHEMA, 300)):
            cache[k] = {"key": list(k), "verdict": (o or {}).get("verdict", "invalid"), "reason": (o or {}).get("reason", "")}
    write_json(cache_path, list(cache.values()))
    return {k: v["verdict"] for k, v in cache.items()}, cache, model


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quant", default=None)
    a = ap.parse_args()
    qs = {q["id"]: q for q in expert_questions()}
    ret = read_json(os.path.join(D, "retrieved.json"))
    results, tsec = ret["results"], ret["true_sections"]
    bank = read_jsonl(QA)
    prompt = lambda i, ans: f"Question: {qs[i]['en']}\nExpected answer: {qs[i]['expected_en']}\nStored answer: {ans}"

    # 1. every shown answer and every answer of the true section, alone
    section_answers = {i: sorted({r["answer"]["en"] for r in bank if section_of(r["chunk_id"]) == s}) for i, s in tsec.items()}
    pairs = {(r["id"], s["answer"]) for r in results for s in r["shown"]} | {(i, x) for i, xs in section_answers.items() for x in xs}
    V, single, model = grade(os.path.join(D, "grades.json"), lambda x: tuple(x["key"]),
                             {p: prompt(*p) for p in sorted(pairs)}, SYSTEM, a.quant, None)
    covered = {i for i, xs in section_answers.items() if any(V[(i, x)] == "full" for x in xs)}

    # 2. the 3 shown answers together, where none is full alone
    shown_set = lambda r: (r["id"], *[s["answer"] for s in r["shown"]])
    sets = {shown_set(r): f"Question: {qs[r['id']]['en']}\nExpected answer: {qs[r['id']]['expected_en']}\n"
                          "Stored answers shown together:\n" + "\n".join(f"{k + 1}. {s['answer']}" for k, s in enumerate(r["shown"]))
            for r in results if r["shown"] and not any(V[(r["id"], s["answer"])] == "full" for s in r["shown"])}
    C, together, _ = grade(os.path.join(D, "grades_together.json"), lambda x: tuple(x["key"]), sets, SYSTEM_TOGETHER, a.quant, model)

    def success(r):
        full = any(V[(r["id"], s["answer"])] == "full" for s in r["shown"]) or C.get(shown_set(r)) == "full"
        return r["section_in_3"] and (full or r["id"] not in covered)

    L = ["# Expert validation (20 questions, Medicine Part 1)", "",
         "Success = the true section is among the 3 shown AND (a `full` answer among the 3 questions shown in it, alone "
         "or together, OR the bank holds no `full` answer, so the section page is the right outcome). Grades by SEA-LION "
         "against the expert answer key. The gate is not applied; `rejected by gate` shows what it would do.", "",
         "| queries | n | section in 3 | success | rejected by gate |", "|---|---|---|---|---|"]
    fails = []
    for name, f in GROUPS:
        rs = [r for r in results if f(r)]
        ok = [success(r) for r in rs]
        L.append(f"| {name} | {len(rs)} | {sum(r['section_in_3'] for r in rs)} | **{sum(ok)}/{len(rs)} "
                 f"({100 * sum(ok) / max(1, len(rs)):.0f}%)** | {sum(r['rejected_by_gate'] for r in rs)} |")
        if name in ("original English", "expert Khmer"):
            fails += [f"{name}: Q{r['id']}" for r, o in zip(rs, ok) if not o]
    L += ["", "Failures on the original questions: " + (", ".join(fails) or "none"), "",
          f"A fully correct stored answer exists for {len(covered)}/{len(qs)} questions.", "",
          "## Per question", "", "| id | question | in bank | success |", "|---|---|---|---|"]
    per = collections.defaultdict(list)
    for r in results:
        per[r["id"]].append(success(r))
    L += [f"| {i} | {q['en'][:80]} | {'yes' if i in covered else 'no'} | {sum(per[i])}/{len(per[i])} |" for i, q in qs.items()]
    L += ["", "## Grades (for clinician review)", ""]
    shown_answers = {(r["id"], s["answer"]) for r in results for s in r["shown"]}
    for i, q in qs.items():
        L += [f"### {i}. {q['en']}", f"Expected: {q['expected_en']}", ""]
        L += [f"- **{v['verdict']}**{'' if k in shown_answers else ' (not shown)'}: {k[1]} ({v['reason']})"
              for k, v in single.items() if k[0] == i and (k in shown_answers or v["verdict"] == "full")]
        L += [f"- together **{v['verdict']}**: " + " | ".join(k[1:]) + f" ({v['reason']})" for k, v in together.items() if k[0] == i]
        L.append("")
    write_text(os.path.join(D, "report.md"), L)
    print("\n".join(L[:12]))


if __name__ == "__main__":
    main()
