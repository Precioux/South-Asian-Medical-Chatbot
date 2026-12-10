#!/usr/bin/env python
"""Q&A bank for offline mode: questions + answers for every chunk, in English, Khmer, Lao and Vietnamese.
SEA-LION-v4-27B-IT via vLLM, JSON-schema constrained output. Run after offline/translate_chunks.py.

    <medbot python> offline/generate_qa.py                       # all stages, all chunks (each stage resumable)
    <medbot python> offline/generate_qa.py --limit 20            # quick test
    <medbot python> offline/generate_qa.py --stages build        # no model: rebuild qa_bank.jsonl + report

Stages (cache in out/offline/qa/):
  gen        English Q&A from text_en: up to 5-20 items per chunk (by chunk length). Each item = question, 2 paraphrases
             (one short/colloquial, one different wording), answer drawn only from the chunk, a verbatim evidence
             quote, and a type. Dropped at once: evidence not found in the chunk, or an answer number that is not in it.
  judge      The model checks each item against the chunk: answer supported (yes/partial/no), question self-contained
             (makes sense without seeing the chunk), clinically useful. Kept: supported=yes and self-contained and useful.
  translate  Kept items -> km/lo/vi, one prompt per chunk and language. The translated chunk (text_km/...) is in the
             prompt so terms match the excerpt shown with the citation. Answers must pass the same checks as chunk
             translation (numbers, units, negation, drug names, script); failures are retried with sampling.
  build      out/offline/qa_bank.jsonl (one row per Q&A, all 4 languages, chunk_id + citation per language),
             near-duplicates within a chunk removed, out/offline/qa/report.md.

The expert validation questions (data/*Validation_Questions*.xlsx) are NEVER shown to the model and never used for
training or tuning: they are the test set (offline/validate_expert.py). Only the question *styles* they show are
described in the prompt (one concrete fact, condition named, thresholds / regimens / score components / mnemonics,
whole regimen in the answer). The Paediatric sheet belongs to other MOH guidelines; the Medicine sheet (20 questions)
is from this guideline.
"""
import argparse, collections, difflib, json, os, re, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from translate_chunks import LANGS, SYSTEM as CHUNK_SYSTEM, Model, check, foreign_letters, log, read_jsonl, right_script  # noqa: E402
from mt_safety_test import numbers  # noqa: E402
from pipeline.common import env, read_config  # noqa: E402
from translate_chunks import normalise  # noqa: E402

D = os.path.join(ROOT, "out", "offline", "qa")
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


# ---------------------------------------------------------------- schemas
def gen_schema(n):
    return {"type": "object", "required": ["items"], "properties": {"items": {
        "type": "array", "maxItems": n, "items": {
            "type": "object", "required": ["type", "question", "paraphrases", "answer", "evidence"],
            "properties": {"type": {"type": "string", "enum": TYPES}, "question": {"type": "string"},
                           "paraphrases": {"type": "array", "minItems": 2, "maxItems": 2, "items": {"type": "string"}},
                           "answer": {"type": "string"}, "evidence": {"type": "string"}}}}}}


JUDGE_SCHEMA = {"type": "object", "required": ["verdicts"], "properties": {"verdicts": {"type": "array", "items": {
    # "reason" is optional: when it was required the model, told to give a reason only when something is wrong,
    # could not close the object and emitted whitespace until the token limit (111 chunks lost, 2026-11-28)
    "type": "object", "required": ["id", "supported", "self_contained", "useful", "paraphrases_ok"],
    "properties": {"id": {"type": "integer"}, "supported": {"type": "string", "enum": ["yes", "partial", "no"]},
                   "self_contained": {"type": "boolean"}, "useful": {"type": "boolean"},
                   "paraphrases_ok": {"type": "array", "items": {"type": "boolean"}}, "reason": {"type": "string"}}}}}}

# Output keys differ from the input labels on purpose: with the same JSON keys in and out, the model copied the
# English question and answer verbatim (2026-11-28: ~50% of items) and only translated the paraphrases.
TR_SCHEMA = {"type": "object", "required": ["items"], "properties": {"items": {"type": "array", "items": {
    "type": "object", "required": ["id", "translated_question", "translated_paraphrases", "translated_answer"],
    "properties": {"id": {"type": "integer"}, "translated_question": {"type": "string"},
                   "translated_paraphrases": {"type": "array", "maxItems": 2, "items": {"type": "string"}},
                   "translated_answer": {"type": "string"}}}}}}


def fmt_items(items):
    """English items as numbered plain text (not JSON), so there is no structure to copy back."""
    out = []
    for x in items:
        out.append(f"[{x['id']}]\nQ: {x['question']}\n" + "".join(f"P{k + 1}: {p}\n" for k, p in enumerate(x["paraphrases"]))
                   + f"A: {x['answer']}")
    return "\n\n".join(out)


def parse_tr(o):
    """Model JSON -> {id: {"question", "paraphrases", "answer"}}."""
    return {d["id"]: {"id": d["id"], "question": d["translated_question"], "paraphrases": d["translated_paraphrases"],
                      "answer": d["translated_answer"]} for d in (o or {}).get("items", [])}


# ---------------------------------------------------------------- helpers
QAModel = Model                                   # gen_json lives in translate_chunks.Model


def norm(s):
    s = re.sub(r"[*_#|`>]+", " ", s.lower())
    s = s.replace("–", "-").replace("—", "-").replace("≥", ">=").replace("≤", "<=")
    return re.sub(r"\s+", " ", s).strip()


def evidence_ok(ev, text, ctx=""):
    """-> (ok, uses_context). Evidence must come from the chunk. The model often stitches a heading and list items
    together ("Triage Level II - Emergency: - Conditions include: - Chest pain") or elides with "...": split there;
    every piece must be in the chunk, except short labels (<= 5 words, e.g. the list's heading "Resuscitation:") that
    are in the context (previous chunk). A longer fact found only in the context fails: the cited excerpt would not
    show it."""
    pieces = [p for p in re.split(r"\.\.\.|…|\s+-\s+|\n", ev) if len(norm(p)) >= 3]
    if not pieces:
        return False, False
    uses_ctx = False
    for p in pieces:
        if _piece_ok(p, text):
            continue
        if ctx and len(norm(p).split()) <= 5 and _piece_ok(p, ctx):
            uses_ctx = True
            continue
        return False, False
    return True, uses_ctx


def _piece_ok(ev, text):
    """Normalised substring, or >= 85% of its words in a same-length window of the chunk (markdown / table cells)."""
    e, t = norm(ev).strip(" :;,."), norm(text)
    if not e:
        return True
    if e in t:
        return True
    ew, tw = e.split(), t.split()
    if not ew:
        return False
    best = 0
    for i in range(0, max(1, len(tw) - len(ew) + 1)):
        win = collections.Counter(tw[i:i + len(ew) + 3])
        best = max(best, sum(min(c, win[w]) for w, c in collections.Counter(ew).items()) / len(ew))
        if best >= 0.85:
            return True
    return False


def answer_numbers_ok(ans, text):
    ref = set(numbers(text)[0])
    return all(x in ref for x in numbers(ans)[0])          # every answer number occurs in the chunk


def n_items(tokens):
    return 5 if tokens < 80 else 10 if tokens < 180 else 15 if tokens < 300 else 20


PREV = {}                                             # chunk_id -> previous chunk text (same section), set in main


def chunk_block(c, lang_text=None, lang=None, context=True):
    head = f"Guideline: {c['citation']}" + (f" > {c['subsection']}" if c.get("subsection") else "")
    s = head
    if context and PREV.get(c["chunk_id"]):
        s += f"\n\nContext, text just before the excerpt (not part of it): ...{PREV[c['chunk_id']][-600:]}"
    s += f"\n\nExcerpt (English):\n{c['text_en']}"
    if lang_text:
        s += f"\n\nExcerpt ({LANGS[lang][1]}):\n{lang_text}"
    return s


def load_cache(name):
    p = os.path.join(D, name)
    return {r["chunk_id"]: r for r in read_jsonl(p)} if os.path.exists(p) else {}


def append(name, recs):
    with open(os.path.join(D, name), "a", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def batches(xs, n=384):
    for i in range(0, len(xs), n):
        yield xs[i:i + n]


# ---------------------------------------------------------------- stages
def stage_gen(m, chunks):
    done = load_cache("gen.jsonl")
    todo = [c for c in chunks if c["chunk_id"] not in done]
    log(f"gen: {len(todo)} chunks ({len(done)} cached)")
    for part in batches(todo):
        ns = [n_items(c["tokens"]) for c in part]
        outs = m.gen_json(GEN_SYSTEM.format(n=max(ns)) if len(set(ns)) == 1 else
                          [GEN_SYSTEM.format(n=n) for n in ns],
                          [chunk_block(c) for c in part], [gen_schema(n) for n in ns], [n * 170 + 200 for n in ns])
        recs = []
        for c, (o,) in zip(part, outs):
            items, dropped, dropped_items = [], collections.Counter(), []
            for it in (o or {}).get("items", []) if o else []:
                for k in ("question", "answer"):
                    it[k] = re.sub(r"\*+|__", "", it[k]).strip()
                it["paraphrases"] = [re.sub(r"\*+|__", "", p).strip() for p in it["paraphrases"]]
                ok, uses_ctx = evidence_ok(it["evidence"], c["text_en"], PREV.get(c["chunk_id"], ""))
                if uses_ctx:
                    it["uses_context"] = True
                if not ok:
                    dropped["evidence"] += 1
                    dropped_items.append({**it, "why": "evidence"})
                elif not answer_numbers_ok(it["answer"], c["text_en"]):
                    dropped["answer_number"] += 1
                    dropped_items.append({**it, "why": "answer_number"})
                else:
                    items.append(it)
            recs.append({"chunk_id": c["chunk_id"], "items": items, "dropped": dict(dropped), "dropped_items": dropped_items,
                         "invalid_json": o is None, "asked": n_items(c["tokens"])})
        append("gen.jsonl", recs)
        done.update({r["chunk_id"]: r for r in recs})
        log(f"gen: {len(done)}/{len(chunks)}; items in batch {sum(len(r['items']) for r in recs)}")
    return done


def stage_judge(m, chunks, gen):
    done = load_cache("judge.jsonl")
    todo = [c for c in chunks if c["chunk_id"] not in done and gen.get(c["chunk_id"], {}).get("items")]
    log(f"judge: {len(todo)} chunks ({len(done)} cached)")
    for part in batches(todo):
        users = []
        for c in part:
            items = [{"id": i, "question": it["question"], "paraphrases": it["paraphrases"], "answer": it["answer"]}
                     for i, it in enumerate(gen[c["chunk_id"]]["items"])]
            users.append(chunk_block(c) + "\n\nItems:\n" + json.dumps(items, ensure_ascii=False, indent=0))
        outs = m.gen_json(JUDGE_SYSTEM, users, JUDGE_SCHEMA, [len(gen[c["chunk_id"]]["items"]) * 150 + 400 for c in part])   # 80/item truncated 111 chunks (2026-11-28)
        recs = []
        for c, (o,) in zip(part, outs):
            v = {d["id"]: d for d in (o or {}).get("verdicts", [])}
            recs.append({"chunk_id": c["chunk_id"], "verdicts": v, "invalid_json": o is None})
        append("judge.jsonl", recs)
        done.update({r["chunk_id"]: r for r in recs})
    return done


META_ANSWER = re.compile(r"\b(the|this) (excerpt|text|passage)\b|\bnot (stated|specified|mentioned|defined)\b", re.I)
LEAKED = {"adrenaline dose anaphylaxis adult?"}          # the old prompt's example, copied into unrelated items


def kept_items(cid, gen, judge):
    """(index, item) pairs that pass the judge, with paraphrases the judge rejected (or the leaked prompt example)
    removed. Answers that talk about the excerpt or say something is not stated are dropped."""
    v = judge.get(cid, {}).get("verdicts", {})
    out = []
    for i, it in enumerate(gen.get(cid, {}).get("items", [])):
        d = v.get(i) or v.get(str(i))
        if not (d and d["supported"] == "yes" and d["self_contained"] and d["useful"]):
            continue
        if META_ANSWER.search(it["answer"]):
            continue
        ok = d.get("paraphrases_ok") or [True] * len(it["paraphrases"])
        paras = [p for p, k in zip(it["paraphrases"], ok + [True] * len(it["paraphrases"])) if k and p.strip()
                 and p.strip().lower() not in LEAKED]
        out.append((i, {**it, "paraphrases": paras}))
    return out


def item_fails(en, t, lang):
    """Answer: the chunk-translation checks. Question and paraphrases: target script, no foreign letters, not empty."""
    if not t:
        return ["missing"]
    fails = check(en["answer"], t["answer"], lang, False)[0]
    copied = lambda x, y: norm(x) == norm(y) and len(re.findall(r"[a-z]{3,}", y.lower())) >= 2   # English left as is
    bad = not t["question"].strip() or not right_script(t["question"], lang) or copied(t["question"], en["question"])
    if len(t["paraphrases"]) != len(en["paraphrases"]):
        bad = True
    for p, pe in zip(t["paraphrases"], en["paraphrases"]):
        bad = bad or not p.strip() or copied(p, pe)
    if bad or any(foreign_letters(x, lang) for x in [t["question"], *t["paraphrases"]]):
        fails.append("question_script")
    return fails


ITEM_SYSTEM = ("You translate one question-answer item of an offline medical assistant from English into {lang} for "
               "health workers. The item has lines Q: (question), P1:/P2: (other ways to ask the same question) and "
               "A: (answer). Output the same lines with the same labels, everything after each label in {lang}: "
               "translate the meaning in this medical context (e.g. 'epi dose' = epinephrine dose, given by injection). "
               "Keep every number, unit and symbol as written, Western digits, never drop a negation, keep drug names "
               "and abbreviations in Latin spelling. Output only the labelled lines.")
LABEL_RE = re.compile(r"^\s*(Q|P1|P2|A)\s*[:：]\s*(.*)$")


def plain_translate_items(m, lang, items):
    """Fallback for items the JSON prompt leaves untranslated: the whole item (question, paraphrases, answer) in one
    plain-text prompt, so each part is translated with the others as context (field-by-field translation turned
    'epi dose adult?' into 'swallow epinephrine ...'). -> list of {"question","paraphrases","answer"} or None."""
    texts = [fmt_items([x]).split("\n", 1)[1] for x in items]               # drop the [id] line
    ps = m.prompts(ITEM_SYSTEM.format(lang=LANGS[lang][1]), texts)
    out = []
    for x, o in zip(items, m.gen(ps, [m.budget(t) for t in texts], script=lang)):
        got = {}
        for line in o[0][0].splitlines():
            mm = LABEL_RE.match(line)
            if mm:
                got[mm.group(1)] = mm.group(2).strip()
        ps_ = [got.get(f"P{k + 1}", "") for k in range(len(x["paraphrases"]))]
        out.append({"question": got["Q"], "paraphrases": ps_, "answer": got["A"]} if "Q" in got and "A" in got else None)
    return out


def stage_translate(m, chunks, gen, judge, langs, retries):
    for lang in langs:
        name = f"tr.{lang}.jsonl"
        done = load_cache(name)
        todo = [c for c in chunks if c["chunk_id"] not in done and kept_items(c["chunk_id"], gen, judge)]
        log(f"translate {lang}: {len(todo)} chunks ({len(done)} cached)")
        system = TR_SYSTEM.format(lang=LANGS[lang][1])
        for part in batches(todo, 256):
            users, src = [], []
            for c in part:
                items = [{"id": i, "question": it["question"], "paraphrases": it["paraphrases"], "answer": it["answer"]}
                         for i, it in kept_items(c["chunk_id"], gen, judge)]
                src.append(items)
                users.append(chunk_block(c, c.get(f"text_{lang}"), lang, context=False) + "\n\nItems to translate:\n\n"
                             + fmt_items(items))
            mts = [min(6000, 300 + sum(4 * len(m.tok(json.dumps(x, ensure_ascii=False))["input_ids"]) for x in items))
                   for items in src]
            outs = m.gen_json(system, users, TR_SCHEMA, mts, script=lang)
            res = []
            for items, (o,) in zip(src, outs):
                got = parse_tr(o)
                row = {}
                for it in items:
                    t = got.get(it["id"])
                    f = item_fails(it, t, lang)
                    row[it["id"]] = {"t": t, "fails": f, "first_fails": f}
                res.append(row)
            # retry with sampling only for answer-content failures; items left untranslated (English kept, missing)
            # go straight to the plain-text fallback below, which fixes them (sampling the JSON prompt again rarely did)
            UNTR = {"missing", "script", "question_script"}
            redo = [(k, i) for k, row in enumerate(res) for i, r in row.items() if r["fails"] and not UNTR & set(r["fails"])]
            if redo and retries:
                log(f"translate {lang}: {len(redo)} items failed a check, retrying")
                ru = [chunk_block(part[k], part[k].get(f"text_{lang}"), lang, context=False) + "\n\nItems to translate:\n\n"
                      + fmt_items([next(x for x in src[k] if x["id"] == i)]) for k, i in redo]
                routs = m.gen_json(system, ru, TR_SCHEMA, 1500, temperature=0.4, n=retries, seed=7, script=lang)
                for (k, i), cands in zip(redo, routs):
                    en = next(x for x in src[k] if x["id"] == i)
                    for o in cands:
                        t = parse_tr(o).get(i)
                        if t is None:
                            continue
                        f = item_fails(en, t, lang)
                        if len(f) < len(res[k][i]["fails"]):
                            res[k][i] = {**res[k][i], "t": t, "fails": f}
            # still untranslated (English left in place, or missing): plain-text path, field by field
            redo = [(k, i) for k, row in enumerate(res) for i, r in row.items()
                    if UNTR & set(r["fails"])]
            if redo:
                log(f"translate {lang}: {len(redo)} items still untranslated, plain-text fallback")
                fields = [next(x for x in src[k] if x["id"] == i) for k, i in redo]
                for (k, i), en, t in zip(redo, fields, plain_translate_items(m, lang, fields)):
                    if t is None:
                        continue
                    t["id"] = i
                    f = item_fails(en, t, lang)
                    if len(f) < len(res[k][i]["fails"]):
                        res[k][i] = {**res[k][i], "t": t, "fails": f, "fallback": True}
            recs = [{"chunk_id": c["chunk_id"], "items": {str(i): r for i, r in row.items()}} for c, row in zip(part, res)]
            append(name, recs)
            done.update({r["chunk_id"]: r for r in recs})
            log(f"translate {lang}: {len(done)} chunks done")


def stage_build(chunks, gen, judge, langs):
    trs = {lang: load_cache(f"tr.{lang}.jsonl") for lang in langs}
    cp = os.path.join(ROOT, "out", "offline", "audit", "consistency.jsonl")       # offline/audit.py --stages consistency
    inconsistent = {r["key"] for r in read_jsonl(cp) if not r["consistent"]} if os.path.exists(cp) else set()
    st = collections.Counter()
    by_type = collections.Counter()
    out_path = os.path.join(ROOT, "out", "offline", "qa_bank.jsonl")
    with open(out_path, "w", encoding="utf-8") as f:
        for c in chunks:
            cid = c["chunk_id"]
            g = gen.get(cid)
            if not g:
                continue
            st["chunks"] += 1
            st["generated"] += len(g["items"]) + sum(g["dropped"].values())
            st["dropped_evidence"] += g["dropped"].get("evidence", 0)
            st["dropped_answer_number"] += g["dropped"].get("answer_number", 0)
            st["chunks_empty"] += not g["items"]
            kept = kept_items(cid, gen, judge)
            st["judged_out"] += len(g["items"]) - len(kept) if cid in judge else 0
            seen = []
            for i, it in kept:
                if f"{cid}_q{i:02d}" in inconsistent:                 # yes/no answer contradicts itself
                    st["inconsistent"] += 1
                    continue
                q = norm(it["question"])
                if any(difflib.SequenceMatcher(None, q, s).ratio() >= 0.9 for s in seen):
                    st["duplicates"] += 1
                    continue
                seen.append(q)
                row = {"qa_id": f"{cid}_q{i:02d}", "chunk_id": cid, "type": it["type"], "source_type": c["source_type"],
                       "citation": {"en": c["citation"]}, "question": {"en": it["question"]},
                       "paraphrases": {"en": it["paraphrases"]}, "answer": {"en": it["answer"]},
                       "evidence_en": it["evidence"], "checks": {}}
                for lang in langs:
                    r = trs[lang].get(cid, {}).get("items", {}).get(str(i))
                    if r and r["t"]:
                        w = lambda en, t: normalise(en, t, lang)                               # 0-9, units
                        row["question"][lang] = w(it["question"], r["t"]["question"])
                        row["paraphrases"][lang] = [w(pe, p) for pe, p in zip(it["paraphrases"], r["t"]["paraphrases"])]
                        row["answer"][lang] = w(it["answer"], r["t"]["answer"])
                        # checks on the normalised text (units / digits fixed at build time)
                        row["checks"][lang] = item_fails(
                            it, {"question": row["question"][lang], "paraphrases": row["paraphrases"][lang],
                                 "answer": row["answer"][lang]}, lang)
                        st[f"{lang}_ok"] += not row["checks"][lang]
                    st[f"{lang}_total"] += 1
                    cit = c.get("metadata", {}).get("i18n", {}).get(lang, {}).get("citation")
                    if cit:
                        row["citation"][lang] = cit
                row["complete"] = all(lang in row["answer"] for lang in langs)
                st["kept"] += 1
                st["complete"] += row["complete"]
                by_type[it["type"]] += 1
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    lines = [f"# Q&A bank ({st['chunks']} chunks)", "",
             f"- generated items: {st['generated']}",
             f"- dropped, evidence not in chunk: {st['dropped_evidence']}",
             f"- dropped, answer number not in chunk: {st['dropped_answer_number']}",
             f"- dropped by the judge (not fully supported / not self-contained / not useful): {st['judged_out']}",
             f"- near-duplicate questions within a chunk: {st['duplicates']}",
             f"- yes/no answers that contradict themselves (offline/audit.py): {st['inconsistent']}",
             f"- **kept: {st['kept']}** ({st['kept'] / max(1, st['chunks']):.1f} per chunk), "
             f"with all 4 languages: {st['complete']}; chunks with no item: {st['chunks_empty']}", "",
             "| lang | answers translated, all checks pass |", "|---|---|"]
    lines += [f"| {l} | {st[f'{l}_ok']}/{st[f'{l}_total']} |" for l in langs]
    lines += ["", "| type | items |", "|---|---|"] + [f"| {t} | {n} |" for t, n in by_type.most_common()]
    open(os.path.join(D, "report.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    json.dump(dict(st), open(os.path.join(D, "report.json"), "w"), indent=1)
    log(f"wrote {out_path}: {st['kept']} Q&A")


def main():
    cfg = read_config()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--chunks", default=None, help="default: out/offline/<offline.chunks name>.translated.jsonl")
    ap.add_argument("--model", default=None, help="default: <env.models_dir>/Gemma-SEA-LION-v4-27B-IT")
    ap.add_argument("--stages", default="gen,judge,translate,build")
    ap.add_argument("--langs", default="km,lo,vi")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--max-len", type=int, default=12288)
    ap.add_argument("--gpu-mem", type=float, default=None, help="default: vLLM default")
    ap.add_argument("--kv-dtype", default="auto", help="auto (bf16) or fp8")
    ap.add_argument("--quant", default=None, help="e.g. fp8 (weight-only on A100)")
    a = ap.parse_args()
    base = os.path.splitext(os.path.basename(cfg.get("offline", {}).get("chunks", "chunks_256.jsonl")))[0]
    path = a.chunks or os.path.join(ROOT, "out", "offline", f"{base}.translated.jsonl")
    all_chunks = read_jsonl(path)
    chunks = all_chunks[: a.limit or None]
    for p_, c in zip([None] + all_chunks[:-1], all_chunks):
        if p_ and p_["section_number"] == c["section_number"]:
            PREV[c["chunk_id"]] = p_["text_en"]
    os.makedirs(D, exist_ok=True)
    stages, langs = a.stages.split(","), a.langs.split(",")
    m = None
    if set(stages) - {"build"}:
        os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")
        m = QAModel(a.model or os.path.join(env("models_dir"), "Gemma-SEA-LION-v4-27B-IT"), a.max_len, a.gpu_mem, a.kv_dtype, quant=a.quant)
    gen = stage_gen(m, chunks) if "gen" in stages else load_cache("gen.jsonl")
    judge = stage_judge(m, chunks, gen) if "judge" in stages else load_cache("judge.jsonl")
    if "translate" in stages:
        missing = sum(1 for c in chunks for l in langs if not c.get(f"text_{l}"))
        if missing:
            log(f"warning: {missing} chunk texts not translated yet; Q&A translation will not see the excerpt for them")
        stage_translate(m, chunks, gen, judge, langs, a.retries)
    if "build" in stages:
        stage_build(chunks, gen, judge, langs)


if __name__ == "__main__":
    main()
