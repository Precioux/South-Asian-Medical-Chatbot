#!/usr/bin/env python
"""Clean the question bank before search: drop, merge and sharpen items that would mislead the matching.

  find       drop meta questions ("What does this section cover?"); merge items whose English questions are near
             identical (BGE-M3 cosine >= 0.95) and whose answers mean the same (>= 0.90), keeping the other wordings as
             `alt_questions`; flag look-alikes: a question close (>= 0.92) to one with a different answer
             ("target urine output?" means 0.5 mL/kg/h in one section and 50 mL/h in haemorrhagic shock)
  rewrite    SEA-LION adds the shortest qualifier from the item's own section that tells it apart from its look-alikes,
             never the answer itself. A rewrite is accepted only if the model, given the new question and the shuffled
             answers of the item and its look-alikes, picks the item's own answer
  translate  accepted rewrites -> km/lo/vi, same prompt and checks as generate_qa.py; a language whose translation
             fails keeps its old question
  build      qa_bank.clean.jsonl + clean/report.md (rewritten items keep `original_question`)

    <emb python>  -m offline.generation.clean_bank --stages find
    <vLLM python> -m offline.generation.clean_bank --stages rewrite,translate,build --quant fp8
"""
import argparse, collections, os, random, re

from offline.common import CHUNKS, LANGS, LLM, OUT, QA, QA_RAW, log, read_json, read_jsonl, section_name, write_json, write_jsonl, write_text
from offline.checkers.checks import normalise

D = os.path.join(OUT, "clean")
Q_DUP, ANS_EQ, Q_CONF, MAX_PARTNERS = 0.95, 0.90, 0.92, 5
META_Q = re.compile(
    r"^(what|which) (does|is|kind of \w+ does) (this|the) (guideline|section|chapter|table|excerpt|text|document)"
    r"( section)? (cover|about|describe)|^what is (this|the) (guideline|section|chapter) about|"
    r"^who (wrote|authored)|^what experts contributed|authors? of (this|the)|"
    r"\b(according to|in|shown in|from) (this|the) (excerpt|table|diagram|figure|column)\b|\bcolumn [a-z]\b|"
    r"\bpurpose of the diagram\b|^what are some examples of procedures covered", re.I)
NUM = re.compile(r"\d+(?:[.,]\d+)?")

RW_SYSTEM = """You maintain the question bank of an offline medical assistant for health workers in Cambodia \
(national guideline: adult emergency medicine and cardiology). A user's question is matched to the closest stored \
question and that item's answer is shown. Some stored questions look almost the same but have DIFFERENT answers, \
because they come from different sections or are about a different condition, patient group, step or setting. \
Then a user gets the wrong answer.
You get one stored item (question, 2 paraphrases, answer, guideline section) and its look-alikes. Rewrite the \
question so that it asks exactly what its own answer answers and could not be mistaken for a look-alike: add the \
shortest qualifier taken from its own section or answer (the condition, patient group, phase, setting, drug, \
score...). Example: "What is the target urine output?" in the haemorrhagic shock section -> "What is the target \
urine output in haemorrhagic shock?".
Rules: never put the answer itself into the question (no number, dose or value that the answer gives); keep it \
natural, the way a health worker would ask; keep the meaning, so the answer still fully answers it. Rewrite the 2 \
paraphrases the same way: P1 short and colloquial (keyword style typed on a phone), P2 a different wording. If the \
question already states what tells it apart, set changed to false and copy it."""
RW_SCHEMA = {"type": "object", "required": ["changed", "question", "paraphrases"],
             "properties": {"changed": {"type": "boolean"}, "question": {"type": "string", "maxLength": 240},
                            "paraphrases": {"type": "array", "minItems": 2, "maxItems": 2,
                                            "items": {"type": "string", "maxLength": 200}}}}
PICK_SYSTEM = """A health worker asks the question below. Several stored answers from a clinical guideline are \
listed, each with its guideline section. Which one answers the question best? Give its number."""


def plain(s):
    """The model marks the added qualifier with markdown (*skin/mucosa*)."""
    return re.sub(r"\s+", " ", re.sub(r"\*+|_{2,}", "", s)).strip()


def same_words(a, b):
    """A rewrite that only adds emphasis or a filler word ("... specifically?") is no rewrite."""
    k = lambda s: re.sub(r"\b(specifically|exactly|particular(ly)?)\b", "", re.sub(r"[^a-z0-9 ]", "", plain(s).lower())).split()
    return k(a) == k(b)


def cached(name):
    return {r["qa_id"]: r for r in read_jsonl(os.path.join(D, name))}


# ---------------------------------------------------------------- find (emb env)
def stage_find(qa):
    import numpy as np
    from offline.common import encode, load_embedder
    drop = {r["qa_id"]: "meta question" for r in qa if META_Q.search(r["question"]["en"])}
    keep = [r for r in qa if r["qa_id"] not in drop]
    m = load_embedder()
    qv, av = encode(m, [r["question"]["en"] for r in keep]), encode(m, [r["answer"]["en"] for r in keep])
    S, A = qv @ qv.T, av @ av.T
    np.fill_diagonal(S, 0)
    dup = (S >= Q_DUP) & (A >= ANS_EQ)
    # merge groups, greedy: complete items first, then the one with the most near-duplicates represents its group
    order = sorted(range(len(keep)), key=lambda i: (not keep[i]["complete"], -int(dup[i].sum()), keep[i]["qa_id"]))
    group_of, merge = {}, {}
    for i in order:
        if i in group_of:
            continue
        group_of[i] = i
        members = [j for j in np.where(dup[i])[0] if j not in group_of]
        for j in members:
            group_of[j] = i
        if members:
            merge[keep[i]["qa_id"]] = [keep[j]["qa_id"] for j in members]
    # look-alikes among the group representatives
    conf = {}
    for i in (i for i in range(len(keep)) if group_of[i] == i):
        cand = [j for j in np.argsort(-S[i])[:50] if S[i, j] >= Q_CONF and A[i, j] < ANS_EQ and group_of[j] == j]
        if cand:
            conf[keep[i]["qa_id"]] = [{"qa_id": keep[j]["qa_id"], "q_cos": round(float(S[i, j]), 3),
                                       "a_cos": round(float(A[i, j]), 3)} for j in cand[:MAX_PARTNERS]]
    write_json(os.path.join(D, "plan.json"), {"params": {"Q_DUP": Q_DUP, "ANS_EQ": ANS_EQ, "Q_CONF": Q_CONF},
                                              "drop": drop, "merge": merge, "confusable": conf})
    log(f"find: {len(qa)} items, {len(drop)} meta, {len(merge)} merge groups absorbing "
        f"{sum(map(len, merge.values()))} items, {len(conf)} look-alikes")


# ---------------------------------------------------------------- rewrite + translate (vLLM env)
def item_text(r, chunks):
    c = chunks[r["chunk_id"]]
    return (f"Section: {section_name(r['citation']['en'])}" + (f" > {c['subsection']}" if c.get("subsection") else "")
            + f"\nQ: {r['question']['en']}\nA: {r['answer']['en']}")


def stage_rewrite(m, qa, chunks, plan):
    done = cached("rewrite.jsonl")
    todo = [q for q in plan["confusable"] if q not in done]
    log(f"rewrite: {len(todo)} look-alikes ({len(done)} cached)")
    if not todo:
        return
    users = []
    for q in todo:
        r = qa[q]
        u = "Stored item:\n" + item_text(r, chunks) + "".join(f"\nP{k + 1}: {p}" for k, p in enumerate(r["paraphrases"]["en"]))
        u += f"\nEvidence in the guideline: {r['evidence_en']}\n\nLook-alikes (different answers):"
        u += "".join(f"\n\n[{k + 1}] " + item_text(qa[p["qa_id"]], chunks) for k, p in enumerate(plan["confusable"][q]))
        users.append(u)
    rw = {q: o for q, (o,) in zip(todo, m.gen_json(RW_SYSTEM, users, RW_SCHEMA, 500, script="vi"))}
    # pick check: does the new question lead to its own answer among the look-alikes' answers?
    chk = [q for q in todo if rw[q] and rw[q]["changed"] and rw[q]["question"].strip()]
    rnd, users, own = random.Random(0), [], []
    for q in chk:
        cands = [q] + [p["qa_id"] for p in plan["confusable"][q]]
        rnd.shuffle(cands)
        own.append(cands.index(q) + 1)
        users.append(f"Question: {rw[q]['question']}\n\nStored answers:" + "".join(
            f"\n\n[{k + 1}] Section: {section_name(qa[c]['citation']['en'])}\n{qa[c]['answer']['en']}" for k, c in enumerate(cands)))
    schemas = [{"type": "object", "required": ["best"], "properties": {"best": {
        "type": "integer", "minimum": 1, "maximum": len(plan["confusable"][q]) + 1}}} for q in chk]
    picks = {q: ((o or {}).get("best"), pos) for q, pos, (o,) in zip(chk, own, m.gen_json(PICK_SYSTEM, users, schemas, 20, script="vi"))}
    recs = []
    for q in todo:
        o, r = rw[q], qa[q]
        rec = {"qa_id": q, "old": r["question"]["en"], "changed": bool(o and o["changed"]), "accepted": False}
        if o:
            rec.update(question=plain(o["question"]), paraphrases=[plain(p) for p in o["paraphrases"]])
        if q in picks:
            leak = (set(NUM.findall(o["question"])) - set(NUM.findall(r["question"]["en"]))) & set(NUM.findall(r["answer"]["en"]))
            rec.update(pick_ok=picks[q][0] == picks[q][1], leak=sorted(leak), noop=same_words(rec["question"], r["question"]["en"]))
            rec["accepted"] = rec["pick_ok"] and not leak and all(rec["paraphrases"]) and not rec["noop"]
        recs.append(rec)
    write_jsonl(os.path.join(D, "rewrite.jsonl"), recs, mode="a")
    log(f"rewrite: {sum(r['changed'] for r in recs)} changed, {sum(r['accepted'] for r in recs)} accepted")


def stage_translate(m, qa, chunks, retries=3):
    from offline.generation import generate_qa as G
    rw = {q: r for q, r in cached("rewrite.jsonl").items() if r["accepted"]}
    for lang in LANGS:
        done = cached(f"tr.{lang}.jsonl")
        todo = [q for q in rw if q not in done and lang in qa[q]["answer"]]
        log(f"translate {lang}: {len(todo)} rewritten items ({len(done)} cached)")
        if not todo:
            continue
        en = [{"id": 0, "question": rw[q]["question"], "paraphrases": rw[q]["paraphrases"], "answer": qa[q]["answer"]["en"]}
              for q in todo]
        jobs = [(G.chunk_block(chunks[qa[q]["chunk_id"]], lang=lang), [e]) for q, e in zip(todo, en)]
        # the stored, checked answer translation is kept: only the question side is judged here
        fails = lambda k, it, t: G.item_fails(it, t and {**t, "answer": qa[todo[k]]["answer"][lang]}, lang)
        res = G.translate_items(m, lang, jobs, retries, 1200, fails)
        recs = [{"qa_id": q, "question": (t or {}).get("question"), "paraphrases": (t or {}).get("paraphrases"), "fails": f}
                for q, row in zip(todo, res) for t, f in row.values()]
        write_jsonl(os.path.join(D, f"tr.{lang}.jsonl"), recs, mode="a")
        log(f"translate {lang}: {sum(not r['fails'] for r in recs)}/{len(recs)} pass")


# ---------------------------------------------------------------- build
def stage_build(rows, plan):
    qa = {r["qa_id"]: r for r in rows}
    rewrites = list(cached("rewrite.jsonl").values())
    rw = {r["qa_id"]: r for r in rewrites if r["accepted"]}
    trs = {l: cached(f"tr.{l}.jsonl") for l in LANGS}
    absorbed = {o for others in plan["merge"].values() for o in others}
    st, out = collections.Counter(), []
    for r in rows:
        q = r["qa_id"]
        if q in plan["drop"] or q in absorbed:
            continue
        r = {**r, "question": dict(r["question"]), "paraphrases": dict(r["paraphrases"])}
        if q in rw:
            r["original_question"] = {"en": r["question"]["en"]}
            r["question"]["en"], r["paraphrases"]["en"] = rw[q]["question"], rw[q]["paraphrases"]
            r["rewritten"] = ["en"]
            for l in LANGS:
                t = trs[l].get(q)
                if l not in r["question"]:
                    continue
                if t and not t["fails"]:
                    r["original_question"][l] = r["question"][l]
                    r["question"][l] = normalise(rw[q]["question"], t["question"], l)
                    r["paraphrases"][l] = [normalise(pe, p, l) for pe, p in zip(rw[q]["paraphrases"], t["paraphrases"])]
                    r["rewritten"].append(l)
                else:
                    st[f"{l}_kept_old"] += 1
        if q in plan["merge"]:
            own = {l: {r["question"][l], *r["paraphrases"].get(l, [])} for l in r["question"]}
            alt = collections.defaultdict(list)
            for o in plan["merge"][q]:
                for l, t in qa[o]["question"].items():
                    alt[l] += [t] + qa[o]["paraphrases"].get(l, [])
            r["alt_questions"] = {l: list(dict.fromkeys(x for x in ts if x not in own.get(l, set()))) for l, ts in alt.items()}
            r["merged_from"] = plan["merge"][q]
        out.append(r)
    write_jsonl(QA, out)
    accepted = [r for r in rewrites if r["accepted"]]
    rejected = [r for r in rewrites if r["changed"] and not r["accepted"]]
    L = ["# Q&A bank cleaning", "", f"{len(rows)} items in, **{len(out)} out** (`{os.path.relpath(QA, OUT)}`).", "",
         f"- meta questions dropped: {len(plan['drop'])}",
         f"- same question, same answer: {len(absorbed)} items merged into {len(plan['merge'])} (kept as `alt_questions`)",
         f"- look-alikes (question cosine >= {Q_CONF}, different answer): {len(plan['confusable'])}; rewritten "
         f"{sum(r['changed'] for r in rewrites)}, accepted after the pick check {len(accepted)} (failed pick "
         f"{sum(r.get('pick_ok') is False for r in rewrites)}, number leak {sum(bool(r.get('leak')) for r in rewrites)})",
         "- rewrites whose translation failed (old question kept): " + ", ".join(f"{l} {st[f'{l}_kept_old']}" for l in LANGS),
         "", "## Dropped meta questions", ""] + [f"- {qa[q]['question']['en']}" for q in plan["drop"]]
    L += ["", "## Rewrites (first 25 accepted)", ""] + [f"- {r['old']}  ->  **{r['question']}**" for r in accepted[:25]]
    L += ["", "## Rejected rewrites (first 10)", ""] + [f"- {r['old']}  ->  {r['question']} (pick ok {r.get('pick_ok')}, "
                                                         f"leak {r.get('leak')})" for r in rejected[:10]]
    write_text(os.path.join(D, "report.md"), L)
    log(f"wrote {QA}: {len(out)} items")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stages", default="find")
    ap.add_argument("--quant", default=None)
    a = ap.parse_args()
    stages = a.stages.split(",")
    rows = read_jsonl(QA_RAW)
    if "find" in stages:
        stage_find(rows)
    plan = read_json(os.path.join(D, "plan.json"))
    qa = {r["qa_id"]: r for r in rows}
    if {"rewrite", "translate"} & set(stages):
        chunks = {c["chunk_id"]: c for c in read_jsonl(CHUNKS)}
        m = LLM(quant=a.quant, max_len=8192)
        if "rewrite" in stages:
            stage_rewrite(m, qa, chunks, plan)
        if "translate" in stages:
            stage_translate(m, qa, chunks)
    if "build" in stages:
        stage_build(rows, plan)


if __name__ == "__main__":
    main()
