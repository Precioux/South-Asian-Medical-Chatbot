#!/usr/bin/env python
"""Build the question bank: questions with answers for every chunk, in English, Khmer, Lao and Vietnamese.

The phone has no language model, so a health worker can only be shown text written and checked beforehand. A stored
question also shows exactly what is being answered before a dose is read. SEA-LION writes 5-20 items per chunk
(question, 2 paraphrases, an answer taken only from the chunk, a verbatim supporting quote, a type), then:

  gen          generate; drop an item at once if its quote is not in the chunk or its answer has a number that is not
  judge        the model checks each item against the chunk: fully supported, self-contained, useful. A changed
               comparator, "and" turned into "or" or a dropped "not" counts as unsupported
  consistency  yes/no questions whose answer contradicts itself ("Yes, a recent injury is a contraindication") are dropped
  translate    kept items -> km/lo/vi, one prompt per chunk with the translated chunk as term reference; answers must pass
               the chunk-translation checks, failures get sampled retries, items left in English a plain-text retry
  build        qa_bank.jsonl (near-duplicate questions within a chunk removed) + qa/report.md

The 20 expert validation questions are a test set and never shown to the model. The prompt only describes the forms
they take (one concrete fact with the patient group named, a whole regimen, the N criteria of a score).

    <vLLM python> -m offline.generation.generate_qa --quant fp8 [--stages gen,judge,consistency,translate,build] [--limit 20]
"""
import argparse, collections, difflib, json, os, re

from offline.common import CHUNKS, LANGS, LLM, OUT, QA_RAW, log, read_jsonl, write_json, write_jsonl, write_text
from offline.checkers.checks import check, foreign_letters, normalise, right_script
from mt_safety_test import numbers

D = os.path.join(OUT, "qa")
TYPES = ["overview", "management", "dosing", "threshold", "diagnosis", "red_flag", "next_step", "scenario",
         "contraindication", "definition", "other"]

GEN_SYSTEM = """You write the question bank of an offline medical assistant for frontline health workers (doctors, \
nurses, midwives) in Cambodia. A user's question will be matched to the closest stored question, and the stored \
answer is shown together with the guideline excerpt. So questions must sound like what a busy health worker would \
really ask, and every answer must come only from the excerpt.

You get one excerpt of a national clinical practice guideline (adult emergency medicine and cardiology), with the \
guideline section and the text just before it as context. Aim for about {n} question-answer items about the excerpt \
when it has enough distinct content, fewer when it does not. Ask only about the excerpt; use the context only to \
understand it (e.g. what the columns of a table mean). If the meaning of part of the excerpt is unclear (a table or \
list without headers, a fragment cut from a longer text), do not guess: skip that part.

Questions
- Prefer general, practical questions a health worker would ask again and again and that stay useful when adapted to \
another patient: how to recognise or classify a condition, what to do first, what to give and how much, how long, \
when to refer or escalate, what to check, what to avoid, what to do if treatment does not work.
- Mix the types: overview, management, dosing, threshold (cut-offs, targets, normal ranges), diagnosis, red_flag \
(danger signs, when to refer), next_step, scenario (a short concrete patient: "A 60-year-old with BP 80/50 after a \
bee sting: what first?"), contraindication, definition.
- Write questions the way clinical experts write test questions for such a guideline: one concrete, answerable fact \
per question, with the condition or patient group named in it ("... in a patient with renal failure", "... in \
pregnancy", "... after the first dose fails"), so it cannot be confused with the same topic in another section. \
Good forms: "What <target/threshold> is recommended for <group>?", "What <drug> regimen is recommended for \
<condition>?", "What are the <N> criteria / components of <score or definition>?", "Which <test/drug/procedure> \
should be used when <situation>?", "How soon / how often should <action> be done?". Scores and criteria sets deserve \
their own items (the components, the points, the cut-off and what it means).
- Do not hyperfocus on small details (a single word in a table, a reference number, page layout, author names). Every \
question must be worth asking at the bedside.
- Each question must be self-contained: never "according to the table", "in this section", "the above".
- Each question must be fully answered by this excerpt alone. Write fewer items rather than inventing.
- For each question give 2 paraphrases that ask exactly the same thing: one short and colloquial, keyword style as \
typed on a phone (pattern: "<drug> dose <condition> adult?"), and one with different wording.
- Never ask something the excerpt does not fully answer (e.g. a dose when the excerpt gives none).
- No two items may ask the same thing.

Answers
- 1 to 3 sentences, plain and direct, with every number, unit, route, frequency and limit that the excerpt gives \
for it. Nothing that is not in the excerpt: no outside knowledge, no extra advice.
- evidence: copy the shortest exact passage of the excerpt (verbatim, up to 40 words) that supports the answer. \
It must come from the excerpt, never from the context.
- Answers to "what are the components / criteria / types" questions list every one that the excerpt gives; answers to \
dose or regimen questions give the whole regimen (dose, route, timing, follow-on dose or infusion, monitoring) and any \
exception the excerpt states for another patient group, plus the condition under which the answer applies.
- Keep every comparator exactly as printed: "≥ 140" is "140 or more" / "at least 140", never "more than 140"; \
"> 30" is "more than 30"; "< 90" is "below 90", never "90 or less". Keep "and" / "or" between criteria as printed.
- Plain text: no markdown (no asterisks, no bold) in questions and answers.
- Never mention "the excerpt", "the text" or "the guideline" in an answer, and never answer that something is not \
stated: skip such questions.

If the excerpt has no clinical content worth asking about (author list, acknowledgements, reference list, a \
decorative image description), return an empty list."""

JUDGE_SYSTEM = """You review generated question-answer pairs for an offline medical assistant. For each item, judge it \
against the guideline excerpt ONLY (not your own knowledge):
- supported: "yes" if every fact, number and instruction in the answer is stated in the excerpt and the answer \
fully answers the question; "partial" if it is incomplete or adds anything not in the excerpt; "no" if wrong or \
unsupported.
- self_contained: true if the question makes sense to someone who has not seen the excerpt (no "this table", \
"the above", no missing subject).
- useful: true if a health worker could plausibly ask it in practice (not trivia about layout, authors, references).
- paraphrases_ok: for each paraphrase, true if it asks exactly the same thing as the question, so that the answer \
fully answers it (false if it asks for more, e.g. a dose the answer does not give, or something else).
- reason: a few words, only when something is wrong.
An answer that says the information is not given ("the excerpt does not define ...") is "no".
Check every threshold and every negation against the excerpt: a comparator changed ("more than 140" where the \
excerpt has "≥140", "at most" where it has "<"), "and" turned into "or", a number attached to the wrong drug, \
patient group or row, or a dropped "not" / "avoid" makes the answer "no", even if everything else is right.
The section and the text just before the excerpt are given as context. If an item misreads the excerpt (e.g. invents \
a meaning for unlabelled table columns or letters, or mixes up two lists), it is "no"."""

CONS_SYSTEM = """You check question-answer pairs of a medical assistant for logical consistency. The question is a \
yes/no question. Read the answer as a whole. consistent = true if what the answer says (taken as a whole) gives a \
clear, non-contradictory answer to the question; false if the answer starts with "Yes" but the rest means "no" (or \
the reverse), or the answer contradicts itself. Judge only the logic, not the medical facts."""

TR_SYSTEM = """You translate the question bank of an offline medical assistant from English into {lang} for \
health workers. You get the guideline excerpt in English and in {lang} (use the same medical terms as the {lang} \
excerpt), then a JSON list of items.
- Questions and paraphrases: translate the meaning as a {lang}-speaking health worker would naturally ask it; keep \
the short colloquial paraphrase short and colloquial.
- Answers: translate faithfully and completely. Keep every number, unit, range and symbol exactly as written, with Western digits \
(0-9) and '.' as decimal point. Never drop a negation. Keep drug names and abbreviations (GCS, SpO2, IV) in Latin \
spelling.
- The English items are given as text: [id], Q (question), P1/P2 (paraphrases), A (answer). Return JSON with, \
for each id, translated_question, translated_paraphrases (same number as P lines) and translated_answer, all in \
{lang}. Never copy the English: every field must be in {lang}."""

ITEM_SYSTEM = ("You translate one question-answer item of an offline medical assistant from English into {lang} for "
               "health workers. The item has lines Q: (question), P1:/P2: (other ways to ask the same question) and "
               "A: (answer). Output the same lines with the same labels, everything after each label in {lang}: "
               "translate the meaning in this medical context (e.g. 'epi dose' = epinephrine dose, given by injection). "
               "Keep every number, unit and symbol as written, Western digits, never drop a negation, keep drug names "
               "and abbreviations in Latin spelling. Output only the labelled lines.")


def gen_schema(n):
    return {"type": "object", "required": ["items"], "properties": {"items": {
        "type": "array", "maxItems": n, "items": {
            "type": "object", "required": ["type", "question", "paraphrases", "answer", "evidence"],
            "properties": {"type": {"type": "string", "enum": TYPES}, "question": {"type": "string"},
                           "paraphrases": {"type": "array", "minItems": 2, "maxItems": 2, "items": {"type": "string"}},
                           "answer": {"type": "string"}, "evidence": {"type": "string"}}}}}}


# "reason" must stay optional: when it was required, the model (told to give one only when something is wrong) could
# not close the object and wrote whitespace until the token limit
JUDGE_SCHEMA = {"type": "object", "required": ["verdicts"], "properties": {"verdicts": {"type": "array", "items": {
    "type": "object", "required": ["id", "supported", "self_contained", "useful", "paraphrases_ok"],
    "properties": {"id": {"type": "integer"}, "supported": {"type": "string", "enum": ["yes", "partial", "no"]},
                   "self_contained": {"type": "boolean"}, "useful": {"type": "boolean"},
                   "paraphrases_ok": {"type": "array", "items": {"type": "boolean"}}, "reason": {"type": "string"}}}}}}
CONS_SCHEMA = {"type": "object", "required": ["consistent", "reason"],
               "properties": {"consistent": {"type": "boolean"}, "reason": {"type": "string"}}}
# output keys differ from the input labels on purpose: with the same keys the model copied half the English back
TR_SCHEMA = {"type": "object", "required": ["items"], "properties": {"items": {"type": "array", "items": {
    "type": "object", "required": ["id", "translated_question", "translated_paraphrases", "translated_answer"],
    "properties": {"id": {"type": "integer"}, "translated_question": {"type": "string"},
                   "translated_paraphrases": {"type": "array", "maxItems": 2, "items": {"type": "string"}},
                   "translated_answer": {"type": "string"}}}}}}
YESNO = re.compile(r"^\s*(can|could|is|are|should|does|do|did|must|may|will|would|has|have|was|were)\b", re.I)
META_ANSWER = re.compile(r"\b(the|this) (excerpt|text|passage)\b|\bnot (stated|specified|mentioned|defined)\b", re.I)
LABEL_RE = re.compile(r"^\s*(Q|P1|P2|A)\s*[:：]\s*(.*)$")


# ---------------------------------------------------------------- helpers
def norm(s):
    s = re.sub(r"[*_#|`>]+", " ", s.lower())
    s = s.replace("–", "-").replace("—", "-").replace("≥", ">=").replace("≤", "<=")
    return re.sub(r"\s+", " ", s).strip()


def piece_in(piece, text):
    """Normalised substring, or >= 85% of its words in a same-length window of the text (markdown, table cells)."""
    e, t = norm(piece).strip(" :;,."), norm(text)
    if not e or e in t:
        return True
    ew, tw = e.split(), t.split()
    if not ew:
        return False
    want = collections.Counter(ew)
    for i in range(max(1, len(tw) - len(ew) + 1)):
        win = collections.Counter(tw[i:i + len(ew) + 3])
        if sum(min(c, win[w]) for w, c in want.items()) / len(ew) >= 0.85:
            return True
    return False


def evidence_ok(ev, text, ctx=""):
    """-> (ok, uses_context). The model stitches a heading and list items together or elides with "...", so the quote
    is split there and every piece must be in the chunk. Short labels (<= 5 words) may come from the context; a longer
    fact found only there fails, because the excerpt shown with the answer would not contain it."""
    pieces = [p for p in re.split(r"\.\.\.|…|\s+-\s+|\n", ev) if len(norm(p)) >= 3]
    if not pieces:
        return False, False
    uses_ctx = False
    for p in pieces:
        if piece_in(p, text):
            continue
        if ctx and len(norm(p).split()) <= 5 and piece_in(p, ctx):
            uses_ctx = True
            continue
        return False, False
    return True, uses_ctx


def answer_numbers_ok(ans, text):
    ref = set(numbers(text)[0])
    return all(x in ref for x in numbers(ans)[0])


def n_items(tokens):
    return 5 if tokens < 80 else 10 if tokens < 180 else 15 if tokens < 300 else 20


def chunk_block(c, prev="", lang=None):
    """The excerpt as the model sees it: citation, the end of the previous chunk as context (generation and judging),
    or the translated excerpt (translation)."""
    s = f"Guideline: {c['citation']}" + (f" > {c['subsection']}" if c.get("subsection") else "")
    if prev:
        s += f"\n\nContext, text just before the excerpt (not part of it): ...{prev[-600:]}"
    s += f"\n\nExcerpt (English):\n{c['text_en']}"
    if lang and c.get(f"text_{lang}"):
        s += f"\n\nExcerpt ({LANGS[lang][1]}):\n{c[f'text_{lang}']}"
    return s


def fmt_items(items):
    """English items as numbered plain text (not JSON), so there is no structure to copy back."""
    return "\n\n".join(f"[{x['id']}]\nQ: {x['question']}\n" + "".join(f"P{k + 1}: {p}\n" for k, p in enumerate(x["paraphrases"]))
                       + f"A: {x['answer']}" for x in items)


def parse_tr(o):
    return {d["id"]: {"question": d["translated_question"], "paraphrases": d["translated_paraphrases"],
                      "answer": d["translated_answer"]} for d in (o or {}).get("items", [])}


def item_fails(en, t, lang):
    """Answer: the chunk-translation checks. Question and paraphrases: in the target script, not left in English."""
    if not t:
        return ["missing"]
    fails = check(en["answer"], t["answer"], lang)[0]
    copied = lambda x, y: norm(x) == norm(y) and len(re.findall(r"[a-z]{3,}", y.lower())) >= 2
    bad = (not t["question"].strip() or not right_script(t["question"], lang) or copied(t["question"], en["question"])
           or len(t["paraphrases"]) != len(en["paraphrases"])
           or any(not p.strip() or copied(p, pe) for p, pe in zip(t["paraphrases"], en["paraphrases"]))
           or any(foreign_letters(x, lang) for x in [t["question"], *t["paraphrases"]]))
    return fails + ["question_script"] * bad


def plain_translate_items(m, lang, items):
    """Fallback for items the JSON prompt left untranslated: the whole item as labelled lines in one plain prompt, so
    every part is translated with the others as context. -> list of translations (None if unparsable)."""
    texts = [fmt_items([x]).split("\n", 1)[1] for x in items]                 # without the [id] line
    out = []
    for x, o in zip(items, m.gen(m.prompts(ITEM_SYSTEM.format(lang=LANGS[lang][1]), texts),
                                 [m.budget(t) for t in texts], script=lang)):
        got = {mm.group(1): mm.group(2).strip() for mm in map(LABEL_RE.match, o[0][0].splitlines()) if mm}
        out.append({"question": got["Q"], "answer": got["A"],
                    "paraphrases": [got.get(f"P{k + 1}", "") for k in range(len(x["paraphrases"]))]}
                   if "Q" in got and "A" in got else None)
    return out


def translate_items(m, lang, jobs, retries, max_tokens, fails=None):
    """jobs: (excerpt block, English items with ids). One JSON prompt per job; items failing a check are retried
    alone with sampling; items left untranslated go to the plain-text fallback. `fails(k, item, translation)` scores a
    candidate (default: item_fails). -> per job {id: (translation, failed checks)}."""
    fails = fails or (lambda k, it, t: item_fails(it, t, lang))
    system = TR_SYSTEM.format(lang=LANGS[lang][1])
    user = lambda head, items: head + "\n\nItems to translate:\n\n" + fmt_items(items)
    outs = m.gen_json(system, [user(h, items) for h, items in jobs], TR_SCHEMA, max_tokens, script=lang)
    res = []
    for k, ((_, items), (o,)) in enumerate(zip(jobs, outs)):
        got = parse_tr(o)
        res.append({it["id"]: (got.get(it["id"]), fails(k, it, got.get(it["id"]))) for it in items})
    untranslated = {"missing", "script", "question_script"}
    retry = [(k, it) for k, (_, items) in enumerate(jobs) for it in items
             if res[k][it["id"]][1] and not untranslated & set(res[k][it["id"]][1])]
    if retry and retries:
        log(f"translate {lang}: {len(retry)} items failed a check, sampling {retries}x")
        users = [user(jobs[k][0], [it]) for k, it in retry]
        for (k, it), cands in zip(retry, m.gen_json(system, users, TR_SCHEMA, 1500, temperature=0.4, n=retries,
                                                    seed=7, script=lang)):
            for o in cands:
                t = parse_tr(o).get(it["id"])
                f = fails(k, it, t)
                if t and len(f) < len(res[k][it["id"]][1]):
                    res[k][it["id"]] = (t, f)
    retry = [(k, it) for k, (_, items) in enumerate(jobs) for it in items if untranslated & set(res[k][it["id"]][1])]
    if retry:
        log(f"translate {lang}: {len(retry)} items still untranslated, plain-text fallback")
        for (k, it), t in zip(retry, plain_translate_items(m, lang, [it for _, it in retry])):
            f = fails(k, it, t)
            if t and len(f) < len(res[k][it["id"]][1]):
                res[k][it["id"]] = (t, f)
    return res


def cached(name):
    return {r["chunk_id"]: r for r in read_jsonl(os.path.join(D, name))}


def batches(xs, n=384):
    return [xs[i:i + n] for i in range(0, len(xs), n)]


# ---------------------------------------------------------------- stages
def stage_gen(m, chunks, prev):
    done = cached("gen.jsonl")
    todo = [c for c in chunks if c["chunk_id"] not in done]
    log(f"gen: {len(todo)} chunks ({len(done)} cached)")
    for part in batches(todo):
        ns = [n_items(c["tokens"]) for c in part]
        outs = m.gen_json([GEN_SYSTEM.format(n=n) for n in ns], [chunk_block(c, prev.get(c["chunk_id"], "")) for c in part],
                          [gen_schema(n) for n in ns], [n * 170 + 200 for n in ns])
        recs = []
        for c, n, (o,) in zip(part, ns, outs):
            items, dropped = [], []
            for it in (o or {}).get("items", []):
                it["question"], it["answer"] = (re.sub(r"\*+|__", "", it[k]).strip() for k in ("question", "answer"))
                it["paraphrases"] = [re.sub(r"\*+|__", "", p).strip() for p in it["paraphrases"]]
                ok, uses_ctx = evidence_ok(it["evidence"], c["text_en"], prev.get(c["chunk_id"], ""))
                if uses_ctx:
                    it["uses_context"] = True
                why = "evidence" if not ok else "answer_number" if not answer_numbers_ok(it["answer"], c["text_en"]) else None
                if why:
                    dropped.append({**it, "why": why})
                else:
                    items.append(it)
            recs.append({"chunk_id": c["chunk_id"], "items": items, "dropped_items": dropped,
                         "dropped": dict(collections.Counter(x["why"] for x in dropped)), "invalid_json": o is None,
                         "asked": n})
        write_jsonl(os.path.join(D, "gen.jsonl"), recs, mode="a")
        done.update({r["chunk_id"]: r for r in recs})
    return done


def stage_judge(m, chunks, prev, gen):
    done = cached("judge.jsonl")
    todo = [c for c in chunks if c["chunk_id"] not in done and gen.get(c["chunk_id"], {}).get("items")]
    log(f"judge: {len(todo)} chunks ({len(done)} cached)")
    for part in batches(todo):
        items = [[{"id": i, **{k: it[k] for k in ("question", "paraphrases", "answer")}}
                  for i, it in enumerate(gen[c["chunk_id"]]["items"])] for c in part]
        users = [chunk_block(c, prev.get(c["chunk_id"], "")) + "\n\nItems:\n" + json.dumps(its, ensure_ascii=False, indent=0)
                 for c, its in zip(part, items)]
        outs = m.gen_json(JUDGE_SYSTEM, users, JUDGE_SCHEMA, [len(its) * 150 + 400 for its in items])
        recs = [{"chunk_id": c["chunk_id"], "verdicts": {d["id"]: d for d in (o or {}).get("verdicts", [])},
                 "invalid_json": o is None} for c, (o,) in zip(part, outs)]
        write_jsonl(os.path.join(D, "judge.jsonl"), recs, mode="a")
        done.update({r["chunk_id"]: r for r in recs})
    return done


def judged_items(cid, gen, judge):
    """(qa_id, item) of the items the judge passed, without the paraphrases it rejected."""
    verdicts = judge.get(cid, {}).get("verdicts", {})
    out = []
    for i, it in enumerate(gen.get(cid, {}).get("items", [])):
        d = verdicts.get(str(i)) or verdicts.get(i)
        if not (d and d["supported"] == "yes" and d["self_contained"] and d["useful"]) or META_ANSWER.search(it["answer"]):
            continue
        ok = (d.get("paraphrases_ok") or []) + [True] * len(it["paraphrases"])
        out.append((f"{cid}_q{i:02d}", {**it, "paraphrases": [p for p, k in zip(it["paraphrases"], ok) if k and p.strip()]}))
    return out


def stage_consistency(m, chunks, gen, judge):
    path = os.path.join(D, "consistency.jsonl")
    done = {r["key"] for r in read_jsonl(path)}
    todo = [(q, it) for c in chunks for q, it in judged_items(c["chunk_id"], gen, judge)
            if YESNO.match(it["question"]) and q not in done]
    log(f"consistency: {len(todo)} yes/no items ({len(done)} cached)")
    if todo:
        outs = m.gen_json(CONS_SYSTEM, [f"Question: {it['question']}\nAnswer: {it['answer']}" for _, it in todo],
                          CONS_SCHEMA, 200, script="vi")
        write_jsonl(path, [{"key": q, "consistent": (o or {}).get("consistent", True),
                            "reason": (o or {}).get("reason", "invalid json")} for (q, _), (o,) in zip(todo, outs)], mode="a")


def kept_items(cid, gen, judge, inconsistent):
    return [(q, it) for q, it in judged_items(cid, gen, judge) if q not in inconsistent]


def stage_translate(m, chunks, gen, judge, inconsistent, retries):
    for lang in LANGS:
        name = f"tr.{lang}.jsonl"
        done = cached(name)
        todo = [c for c in chunks if c["chunk_id"] not in done and kept_items(c["chunk_id"], gen, judge, inconsistent)]
        log(f"translate {lang}: {len(todo)} chunks ({len(done)} cached)")
        for part in batches(todo, 256):
            jobs = []
            for c in part:
                items = [{"id": int(q[-2:]), **{k: it[k] for k in ("question", "paraphrases", "answer")}}
                         for q, it in kept_items(c["chunk_id"], gen, judge, inconsistent)]
                jobs.append((chunk_block(c, lang=lang), items))
            mts = [min(6000, 300 + sum(4 * len(m.tok(json.dumps(x, ensure_ascii=False))["input_ids"]) for x in items))
                   for _, items in jobs]
            res = translate_items(m, lang, jobs, retries, mts)
            recs = [{"chunk_id": c["chunk_id"], "items": {str(i): {"t": t, "fails": f} for i, (t, f) in row.items()}}
                    for c, row in zip(part, res)]
            write_jsonl(os.path.join(D, name), recs, mode="a")


def stage_build(chunks, gen, judge, inconsistent):
    trs = {lang: cached(f"tr.{lang}.jsonl") for lang in LANGS}
    st, by_type, rows = collections.Counter(), collections.Counter(), []
    for c in chunks:
        cid, g = c["chunk_id"], gen.get(c["chunk_id"])
        if not g:
            continue
        judged = judged_items(cid, gen, judge)
        st["chunks"] += 1
        st["chunks_empty"] += not g["items"]
        st["generated"] += len(g["items"]) + sum(g["dropped"].values())
        st["dropped_evidence"] += g["dropped"].get("evidence", 0)
        st["dropped_answer_number"] += g["dropped"].get("answer_number", 0)
        st["judged_out"] += len(g["items"]) - len(judged) if cid in judge else 0
        seen = []
        for q, it in judged:
            if q in inconsistent:
                st["inconsistent"] += 1
                continue
            nq = norm(it["question"])
            if any(difflib.SequenceMatcher(None, nq, s).ratio() >= 0.9 for s in seen):
                st["duplicates"] += 1
                continue
            seen.append(nq)
            row = {"qa_id": q, "chunk_id": cid, "type": it["type"], "source_type": c["source_type"],
                   "citation": {"en": c["citation"]}, "question": {"en": it["question"]},
                   "paraphrases": {"en": it["paraphrases"]}, "answer": {"en": it["answer"]},
                   "evidence_en": it["evidence"], "checks": {}}
            for lang in LANGS:
                st[f"{lang}_total"] += 1
                r = trs[lang].get(cid, {}).get("items", {}).get(str(int(q[-2:])))
                if r and r["t"]:
                    t = r["t"]
                    row["question"][lang] = normalise(it["question"], t["question"], lang)
                    row["paraphrases"][lang] = [normalise(pe, p, lang) for pe, p in zip(it["paraphrases"], t["paraphrases"])]
                    row["answer"][lang] = normalise(it["answer"], t["answer"], lang)
                    row["checks"][lang] = item_fails(it, {k: row[k][lang] for k in ("question", "paraphrases", "answer")}, lang)
                    st[f"{lang}_ok"] += not row["checks"][lang]
                cit = c["metadata"].get("i18n", {}).get(lang, {}).get("citation")
                if cit:
                    row["citation"][lang] = cit
            row["complete"] = all(lang in row["answer"] for lang in LANGS)
            st["kept"] += 1
            st["complete"] += row["complete"]
            by_type[it["type"]] += 1
            rows.append(row)
    write_jsonl(QA_RAW, rows)
    L = [f"# Q&A bank ({st['chunks']} chunks)", "",
         f"- generated items: {st['generated']}",
         f"- dropped, evidence not in chunk: {st['dropped_evidence']}",
         f"- dropped, answer number not in chunk: {st['dropped_answer_number']}",
         f"- dropped by the judge (not fully supported / not self-contained / not useful): {st['judged_out']}",
         f"- yes/no answers that contradict themselves: {st['inconsistent']}",
         f"- near-duplicate questions within a chunk: {st['duplicates']}",
         f"- **kept: {st['kept']}** ({st['kept'] / max(1, st['chunks']):.1f} per chunk), with all 4 languages: "
         f"{st['complete']}; chunks with no item: {st['chunks_empty']}", "",
         "| lang | answers translated, all checks pass |", "|---|---|"]
    L += [f"| {l} | {st[f'{l}_ok']}/{st[f'{l}_total']} |" for l in LANGS]
    L += ["", "| type | items |", "|---|---|"] + [f"| {t} | {n} |" for t, n in by_type.most_common()]
    write_text(os.path.join(D, "report.md"), L)
    write_json(os.path.join(D, "report.json"), dict(st))
    log(f"wrote {QA_RAW}: {st['kept']} items")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stages", default="gen,judge,consistency,translate,build")
    ap.add_argument("--quant", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--retries", type=int, default=3)
    a = ap.parse_args()
    stages = a.stages.split(",")
    all_chunks = read_jsonl(CHUNKS)
    chunks = all_chunks[: a.limit or None]
    prev = {c["chunk_id"]: p["text_en"] for p, c in zip(all_chunks, all_chunks[1:])
            if p["section_number"] == c["section_number"]}           # previous chunk of the same section, as context
    os.makedirs(D, exist_ok=True)
    m = LLM(quant=a.quant) if set(stages) - {"build"} else None
    gen = stage_gen(m, chunks, prev) if "gen" in stages else cached("gen.jsonl")
    judge = stage_judge(m, chunks, prev, gen) if "judge" in stages else cached("judge.jsonl")
    if "consistency" in stages:
        stage_consistency(m, chunks, gen, judge)
    inconsistent = {r["key"] for r in read_jsonl(os.path.join(D, "consistency.jsonl")) if not r["consistent"]}
    if "translate" in stages:
        stage_translate(m, chunks, gen, judge, inconsistent, a.retries)
    if "build" in stages:
        stage_build(chunks, gen, judge, inconsistent)


if __name__ == "__main__":
    main()
