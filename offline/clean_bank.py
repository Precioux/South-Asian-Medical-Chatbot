#!/usr/bin/env python
"""Clean the Q&A bank before search: out/offline/qa_bank.jsonl -> out/offline/qa_bank.clean.jsonl (cache: out/offline/clean/).

    <emb python>    offline/clean_bank.py --stages find                  # BGE-M3 (GPU if free, else CPU)
    <medbot python> offline/clean_bank.py --stages rewrite,translate --quant fp8     # SEA-LION via vLLM
    <medbot python> offline/clean_bank.py --stages build                 # no model

Stages:
  find       drop  meta questions ("What does this section cover?", "Who wrote this section?", "according to this
                   excerpt ..."): not self-contained, and identical across sections.
             merge items whose English questions are near-identical (BGE-M3 cosine >= Q_DUP) AND whose answers mean
                   the same (answer cosine >= ANS_EQ). Overlapping chunks generated them twice. The kept item gets the
                   other items' questions and paraphrases as `alt_questions` (every language): more ways to match it.
             confusable  items whose question is close (cosine >= Q_CONF) to an item with a DIFFERENT answer
                   ("What is the target urine output?": 0.5 mL/kg/h in the ER assessment, 50 ml/h in haemorrhagic
                   shock). These go to `rewrite`.
  rewrite    SEA-LION rewrites each confusable question (and its 2 paraphrases) with the shortest qualifier from its own
             section / answer that tells it apart from the listed look-alikes, never with the answer itself. Check:
             the model gets the new question and the answers of the item + look-alikes (shuffled) and must pick the
             item's own answer; otherwise the old question is kept. A new number that is in the answer -> rejected.
  translate  accepted rewrites -> km/lo/vi (question + paraphrases; the stored translated answer is kept), same prompt
             and checks as offline/generate_qa.py (translated chunk as term reference, sampling retries, plain-text
             fallback). A language whose translation fails keeps its old question.
  build      qa_bank.clean.jsonl + clean/report.md. Rewritten items keep `original_question`.
"""
import argparse, collections, json, os, random, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "out", "offline", "clean")
QA = os.path.join(ROOT, "out", "offline", "qa_bank.jsonl")
OUT = os.path.join(ROOT, "out", "offline", "qa_bank.clean.jsonl")
CHUNKS = os.path.join(ROOT, "out", "offline", "chunks_256.translated.jsonl")
OLD_DATA = os.path.join(ROOT, "out", "offline", "embed", "data.json")
TR_LANGS = ["km", "lo", "vi"]
Q_DUP, ANS_EQ, Q_CONF = 0.95, 0.90, 0.92
MAX_PARTNERS = 5

META_Q = re.compile(
    r"^(what|which) (does|is|kind of \w+ does) (this|the) (guideline|section|chapter|table|excerpt|text|document)"
    r"( section)? (cover|about|describe)|^what is (this|the) (guideline|section|chapter) about|"
    r"^who (wrote|authored)|^what experts contributed|authors? of (this|the)|"
    r"\b(according to|in|shown in|from) (this|the) (excerpt|table|diagram|figure|column)\b|\bcolumn [a-z]\b|"
    r"\bpurpose of the diagram\b|^what are some examples of procedures covered", re.I)
NUM = re.compile(r"\d+(?:[.,]\d+)?")


def plain(s):
    """The model marks the added qualifier with markdown (*skin/mucosa*): removed."""
    return re.sub(r"\s+", " ", re.sub(r"\*+|_{2,}", "", s)).strip()


def same_words(a, b):
    """True if a rewrite only adds emphasis or a filler word ("... hypovolemic shock specifically?")."""
    k = lambda s: re.sub(r"\b(specifically|exactly|particular(ly)?)\b", "", re.sub(r"[^a-z0-9 ]", "", plain(s).lower())).split()
    return k(a) == k(b)


def log(m):
    import time
    print(time.strftime("%H:%M:%S"), m, flush=True)


def rj(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def wj(p, o):
    json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def append(name, recs):
    with open(os.path.join(D, name), "a", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def cache(name):
    p = os.path.join(D, name)
    return {r["qa_id"]: r for r in rj(p)} if os.path.exists(p) else {}


def section_of(cid):
    return int(re.match(r"s(\d+)_", cid).group(1))


# ---------------------------------------------------------------- find
def stage_find():
    import numpy as np
    import embed_eval as E
    qa = rj(QA)
    drop = {r["qa_id"]: "meta question" for r in qa if META_Q.search(r["question"]["en"])}
    keep = [r for r in qa if r["qa_id"] not in drop]
    m = E.load_model("BGE-M3", device="cuda" if _cuda() else "cpu")
    qv = E.encode(m, "BGE-M3", [r["question"]["en"] for r in keep])
    av = E.encode(m, "BGE-M3", [r["answer"]["en"] for r in keep])
    S, A = qv @ qv.T, av @ av.T
    np.fill_diagonal(S, 0)
    # merge groups, greedy: representative = complete item first, then the one with the most near-duplicates
    n = len(keep)
    dup = (S >= Q_DUP) & (A >= ANS_EQ)
    order = sorted(range(n), key=lambda i: (not keep[i]["complete"], -int(dup[i].sum()), keep[i]["qa_id"]))
    group_of, merge = {}, {}
    for i in order:
        if i in group_of:
            continue
        group_of[i] = i
        members = [j for j in np.where(dup[i])[0] if j not in group_of and A[i, j] >= ANS_EQ]
        for j in members:
            group_of[j] = i
        if members:
            merge[keep[i]["qa_id"]] = [keep[j]["qa_id"] for j in members]
    # confusable: close question, different answer, after merging (pairs inside one group are not confusable)
    conf = {}
    for i in range(n):
        if group_of[i] != i:
            continue
        cand = [j for j in np.argsort(-S[i])[:50] if S[i, j] >= Q_CONF and A[i, j] < ANS_EQ and group_of[j] == j]
        if cand:
            conf[keep[i]["qa_id"]] = [{"qa_id": keep[j]["qa_id"], "q_cos": round(float(S[i, j]), 3),
                                       "a_cos": round(float(A[i, j]), 3)} for j in cand[:MAX_PARTNERS]]
    old = set(json.load(open(OLD_DATA))["items"]) if os.path.exists(OLD_DATA) else None
    new_ids = sorted(r["qa_id"] for r in qa if old is not None and r["qa_id"] not in old)
    if os.path.exists(os.path.join(D, "plan.json")):                     # new_items: the bank before the judge fix
        new_ids = json.load(open(os.path.join(D, "plan.json"))).get("new_items") or new_ids
    plan = {"params": {"Q_DUP": Q_DUP, "ANS_EQ": ANS_EQ, "Q_CONF": Q_CONF}, "drop": drop, "merge": merge,
            "confusable": conf, "new_items": new_ids}
    wj(os.path.join(D, "plan.json"), plan)
    log(f"find: {len(qa)} items, drop {len(drop)} meta, {len(merge)} merge groups absorbing "
        f"{sum(map(len, merge.values()))} items, {len(conf)} confusable items, {len(new_ids)} items new since the judge fix")


def _cuda():
    try:
        import torch
        return torch.cuda.is_available()
    except Exception:
        return False


# ---------------------------------------------------------------- rewrite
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


def pick_schema(k):
    return {"type": "object", "required": ["best"], "properties": {"best": {"type": "integer", "minimum": 1, "maximum": k}}}


def section_name(r):
    return re.sub(r",\s*p\.\s*\d+.*$", "", r["citation"]["en"])


def item_text(r, chunks, with_answer=True):
    c = chunks[r["chunk_id"]]
    s = f"Section: {section_name(r)}" + (f" > {c['subsection']}" if c.get("subsection") else "")
    s += f"\nQ: {r['question']['en']}"
    if with_answer:
        s += f"\nA: {r['answer']['en']}"
    return s


def stage_rewrite(m, qa, chunks, plan):
    done = cache("rewrite.jsonl")
    todo = [q for q in plan["confusable"] if q not in done]
    log(f"rewrite: {len(todo)} confusable items ({len(done)} cached)")
    if not todo:
        return
    users = []
    for q in todo:
        r = qa[q]
        u = "Stored item:\n" + item_text(r, chunks) + "".join(f"\nP{k + 1}: {p}" for k, p in enumerate(r["paraphrases"]["en"]))
        u += f"\nEvidence in the guideline: {r['evidence_en']}\n\nLook-alikes (different answers):"
        for k, p in enumerate(plan["confusable"][q]):
            u += f"\n\n[{k + 1}] " + item_text(qa[p["qa_id"]], chunks)
        users.append(u)
    outs = m.gen_json(RW_SYSTEM, users, RW_SCHEMA, 500, script="vi")          # 'vi' mask = Latin letters only
    rw = {q: o for q, (o,) in zip(todo, outs)}
    # discrimination check on the changed questions
    chk = [q for q in todo if rw[q] and rw[q]["changed"] and rw[q]["question"].strip()]
    rnd = random.Random(0)
    users, own_pos = [], []
    for q in chk:
        cands = [q] + [p["qa_id"] for p in plan["confusable"][q]]
        rnd.shuffle(cands)
        own_pos.append(cands.index(q) + 1)
        users.append(f"Question: {rw[q]['question']}\n\nStored answers:" + "".join(
            f"\n\n[{k + 1}] Section: {section_name(qa[c])}\n{qa[c]['answer']['en']}" for k, c in enumerate(cands)))
    schemas = [pick_schema(len(plan["confusable"][q]) + 1) for q in chk]
    picks = {q: ((o or {}).get("best"), pos) for q, pos, (o,) in
             zip(chk, own_pos, m.gen_json(PICK_SYSTEM, users, schemas, 20, script="vi"))}
    recs = []
    for q in todo:
        o, r = rw[q], qa[q]
        rec = {"qa_id": q, "old": r["question"]["en"], "changed": bool(o and o["changed"]), "accepted": False}
        if o:
            rec.update(question=plain(o["question"]), paraphrases=[plain(p) for p in o["paraphrases"]])
        if q in picks:
            got, pos = picks[q]
            rec["pick_ok"] = got == pos
            leak = set(NUM.findall(o["question"])) - set(NUM.findall(r["question"]["en"]))
            leak &= set(NUM.findall(r["answer"]["en"]))
            rec["leak"] = sorted(leak)
            rec["noop"] = same_words(rec["question"], r["question"]["en"])
            rec["accepted"] = rec["pick_ok"] and not leak and all(rec["paraphrases"]) and not rec["noop"]
        recs.append(rec)
    append("rewrite.jsonl", recs)
    log(f"rewrite: {sum(r['changed'] for r in recs)} changed, {sum(r['accepted'] for r in recs)} accepted "
        f"({sum(r.get('pick_ok') is False for r in recs)} failed the pick check, {sum(bool(r.get('leak')) for r in recs)} leaked a number)")


# ---------------------------------------------------------------- translate
def stage_translate(m, qa, chunks, retries=3):
    import generate_qa as G
    from translate_chunks import LANGS
    rw = {q: r for q, r in cache("rewrite.jsonl").items() if r["accepted"]}
    for lang in TR_LANGS:
        name = f"tr.{lang}.jsonl"
        done = cache(name)
        todo = [q for q in rw if q not in done and lang in qa[q]["answer"]]
        log(f"translate {lang}: {len(todo)} rewritten items ({len(done)} cached)")
        if not todo:
            continue
        system = G.TR_SYSTEM.format(lang=LANGS[lang][1])
        en = {q: {"id": 0, "question": rw[q]["question"], "paraphrases": rw[q]["paraphrases"], "answer": qa[q]["answer"]["en"]}
              for q in todo}

        def user(q):
            c = chunks[qa[q]["chunk_id"]]
            return G.chunk_block(c, c.get(f"text_{lang}"), lang, context=False) + "\n\nItems to translate:\n\n" + G.fmt_items([en[q]])

        def fails(q, t):
            if not t:
                return ["missing"]
            # the stored (checked) answer translation is kept: only the question side is checked here
            return G.item_fails(en[q], {**t, "answer": qa[q]["answer"][lang]}, lang)
        res = {}
        for q, (o,) in zip(todo, m.gen_json(system, [user(q) for q in todo], G.TR_SCHEMA, 1200, script=lang)):
            t = G.parse_tr(o).get(0)
            res[q] = (t, fails(q, t))
        redo = [q for q in todo if res[q][1]]
        if redo and retries:
            log(f"translate {lang}: {len(redo)} failed a check, sampling {retries}x")
            for q, cands in zip(redo, m.gen_json(system, [user(q) for q in redo], G.TR_SCHEMA, 1200, temperature=0.4,
                                                 n=retries, seed=7, script=lang)):
                for o in cands:
                    t = G.parse_tr(o).get(0)
                    f = fails(q, t)
                    if len(f) < len(res[q][1]):
                        res[q] = (t, f)
        redo = [q for q in todo if res[q][1]]
        if redo:
            log(f"translate {lang}: {len(redo)} still failing, plain-text fallback")
            for q, t in zip(redo, G.plain_translate_items(m, lang, [en[q] for q in redo])):
                f = fails(q, t)
                if t and len(f) < len(res[q][1]):
                    res[q] = (t, f)
        append(name, [{"qa_id": q, "question": (t or {}).get("question"), "paraphrases": (t or {}).get("paraphrases"),
                       "fails": f} for q, (t, f) in res.items()])
        log(f"translate {lang}: {sum(not f for _, f in res.values())}/{len(res)} pass")


# ---------------------------------------------------------------- build
def stage_build(qa_rows, plan):
    from translate_chunks import normalise
    qa = {r["qa_id"]: r for r in qa_rows}
    rw = {q: r for q, r in cache("rewrite.jsonl").items() if r["accepted"]}
    trs = {l: cache(f"tr.{l}.jsonl") for l in TR_LANGS}
    absorbed = {o: rep for rep, others in plan["merge"].items() for o in others}
    st = collections.Counter()
    with open(OUT, "w", encoding="utf-8") as f:
        for r in qa_rows:
            q = r["qa_id"]
            if q in plan["drop"]:
                st["dropped_meta"] += 1
                continue
            if q in absorbed:
                st["merged_away"] += 1
                continue
            r = json.loads(json.dumps(r))
            if q in rw:
                r["original_question"] = {"en": r["question"]["en"]}
                r["question"]["en"], r["paraphrases"]["en"] = rw[q]["question"], rw[q]["paraphrases"]
                r["rewritten"] = ["en"]
                for l in TR_LANGS:
                    t = trs[l].get(q)
                    if l in r["question"] and t and not t["fails"]:
                        r["original_question"][l] = r["question"][l]
                        r["question"][l] = normalise(rw[q]["question"], t["question"], l)
                        r["paraphrases"][l] = [normalise(pe, p, l) for pe, p in zip(rw[q]["paraphrases"], t["paraphrases"])]
                        r["rewritten"].append(l)
                    elif l in r["question"]:
                        st[f"rewrite_{l}_kept_old"] += 1
                st["rewritten"] += 1
            if q in plan["merge"]:
                alt = collections.defaultdict(list)
                for o in plan["merge"][q]:
                    for l, t in qa[o]["question"].items():
                        alt[l] += [t] + qa[o]["paraphrases"].get(l, [])
                own = {l: {r["question"][l], *r["paraphrases"].get(l, [])} for l in r["question"]}
                r["alt_questions"] = {l: list(dict.fromkeys(x for x in ts if x not in own.get(l, set()))) for l, ts in alt.items()}
                r["merged_from"] = plan["merge"][q]
                st["merge_groups"] += 1
            st["kept"] += 1
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    rwall = list(cache("rewrite.jsonl").values())
    ex = [r for r in rwall if r["accepted"]][:25]
    rej = [r for r in rwall if r["changed"] and not r["accepted"]][:10]
    lines = ["# Q&A bank cleaning", "", f"{len(qa_rows)} items in, **{st['kept']} out** (`out/offline/qa_bank.clean.jsonl`).", "",
             f"- meta questions dropped: {st['dropped_meta']}",
             f"- same-question same-answer items merged into another item: {st['merged_away']} ({st['merge_groups']} groups; "
             f"their questions/paraphrases kept as `alt_questions`)",
             f"- confusable items (question cosine >= {Q_CONF} to an item with a different answer): {len(plan['confusable'])}; "
             f"rewritten: {sum(r['changed'] for r in rwall)}, accepted after the pick check: {st['rewritten']} "
             f"(failed pick {sum(r.get('pick_ok') is False for r in rwall)}, number leak {sum(bool(r.get('leak')) for r in rwall)})",
             "- rewrites whose translation failed (old question kept in that language): "
             + ", ".join(f"{l} {st[f'rewrite_{l}_kept_old']}" for l in TR_LANGS), "",
             "## Dropped meta questions", ""] + [f"- {qa[q]['question']['en']}" for q in plan["drop"]] + \
            ["", "## Rewrites (first 25 accepted)", ""] + [f"- {r['old']}  ->  **{r['question']}**" for r in ex] + \
            ["", "## Rejected rewrites (first 10)", ""] + \
            [f"- {r['old']}  ->  {r['question']} (pick ok {r.get('pick_ok')}, leak {r.get('leak')})" for r in rej]
    open(os.path.join(D, "report.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    log(" | ".join(f"{k} {v}" for k, v in st.items()))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stages", default="find")
    ap.add_argument("--quant", default=None)
    ap.add_argument("--max-len", type=int, default=8192)
    a = ap.parse_args()
    os.makedirs(D, exist_ok=True)
    st = a.stages.split(",")
    if "find" in st:
        stage_find()
    if not {"rewrite", "translate", "build"} & set(st):
        return
    plan = json.load(open(os.path.join(D, "plan.json"), encoding="utf-8"))
    rows = rj(QA)
    qa = {r["qa_id"]: r for r in rows}
    chunks = {c["chunk_id"]: c for c in rj(CHUNKS)}
    if {"rewrite", "translate"} & set(st):
        from pipeline.common import env
        from translate_chunks import Model
        os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")
        m = Model(os.path.join(env("models_dir"), "Gemma-SEA-LION-v4-27B-IT"), a.max_len, quant=a.quant)
        if "rewrite" in st:
            stage_rewrite(m, qa, chunks, plan)
        if "translate" in st:
            stage_translate(m, qa, chunks)
    if "build" in st:
        stage_build(rows, plan)


if __name__ == "__main__":
    main()
