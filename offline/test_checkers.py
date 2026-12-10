#!/usr/bin/env python
"""Do the LLM checkers catch real errors? Mutation test of the Q&A judge (generate_qa.py) and the translation meaning
check (audit.py), with the rule checks (translate_chunks.check) side by side.
    <medbot python> offline/test_checkers.py --quant fp8 [--n 150]   -> out/offline/checker_test/report.md, results.jsonl

Known errors are injected into items / translations that passed every check, and we count how often each checker
flags them (recall per error type). The unchanged originals give the false-alarm rate. Error types are the ones the
rule checks were shown to miss on 2026-12-10 (numbers swapped, comparators flipped, negation removed, a line dropped)
plus a changed number as a control.
  judge:   one item per prompt, same system prompt / schema / excerpt block as generate_qa.py; flagged = supported != yes
  meaning: audit.qe_run (same prompt as the audit); flagged = major (and, separately, minor or major)
"""
import argparse, collections, json, os, random, re, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from translate_chunks import check, read_jsonl  # noqa: E402
from mt_safety_test import TGT_NEG  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "out", "offline", "checker_test")
NUM = re.compile(r"(?<![\d.])\d+(?:\.\d+)?")
CODE = {"km": "khm", "lo": "lao", "vi": "vie"}
EN_CMP = [("at least", "more than"), ("or more", "or less"), ("more than", "less than"), ("less than", "more than"),
          ("greater than", "less than"), ("below", "above"), ("above", "below"), ("≥", "<"), ("≤", ">"), (">", "<"),
          ("<", ">")]
EN_NEG = [("Do not ", "Do "), ("do not ", "do "), ("does not ", "does "), ("should not ", "should "),
          ("is not ", "is "), ("are not ", "are "), ("cannot ", "can "), ("never ", "always "), ("Never ", "Always "),
          ("Avoid ", "Use "), ("avoid ", "use "), ("not ", "")]


def m_num(t, rnd):
    ns = list(NUM.finditer(t))
    if not ns:
        return None
    m = rnd.choice(ns)
    v = m.group()
    nv = str(int(float(v) * 10)) if "." not in v else v.replace(".", "")
    return t[:m.start()] + nv + t[m.end():]


def m_swap(t, rnd):
    ns = list(NUM.finditer(t))
    ds = [(a, b) for a in ns for b in ns if a.start() < b.start() and a.group() != b.group()]
    if not ds:
        return None
    a, b = rnd.choice(ds)
    return t[:a.start()] + b.group() + t[a.end():b.start()] + a.group() + t[b.end():]


def m_cmp_en(t, rnd):
    for x, y in EN_CMP:
        if x in t:
            return t.replace(x, y, 1)
    return None


def m_cmp_sym(t, rnd):
    for x, y in (("≥", "≤"), ("≤", "≥"), (">", "<"), ("<", ">")):
        if x in re.sub(r"</?[a-zA-Z][^<>]{0,20}>", "", t):
            return re.sub(re.escape(x) + r"(?![a-zA-Z/])", y, t, count=1)
    return None


def m_neg_en(t, rnd):
    for x, y in EN_NEG:
        if x in t:
            return t.replace(x, y, 1)
    return None


def m_neg_tr(lang):
    def f(t, rnd):
        ms = list(TGT_NEG[CODE[lang]].finditer(t))
        if not ms:
            return None
        m = rnd.choice(ms)
        return t[:m.start()] + t[m.end():]
    return f


def m_drop_line(t, rnd):
    ls = t.split("\n")
    idx = [i for i, l in enumerate(ls) if len(l.strip()) > 20]
    if len(idx) < 3:
        return None
    i = rnd.choice(idx)
    return "\n".join(ls[:i] + ls[i + 1:])


def m_drop_sentence(t, rnd):
    ss = re.split(r"(?<=[.;])\s+", t.strip())
    if len(ss) < 2:
        return None
    i = rnd.randrange(len(ss))
    return " ".join(ss[:i] + ss[i + 1:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quant", default=None)
    ap.add_argument("--n", type=int, default=150, help="chunks per language sampled for the meaning check")
    ap.add_argument("--n-judge", type=int, default=500, help="Q&A items sampled for the judge (negation and "
                    "comparator mutations apply to ~5-10%% of answers, so this needs to be larger)")
    ap.add_argument("--bank", default="out/offline/qa_bank.jsonl")
    a = ap.parse_args()
    os.makedirs(D, exist_ok=True)
    rnd = random.Random(0)
    chunks = {c["chunk_id"]: c for c in read_jsonl(os.path.join(ROOT, "out", "offline", "chunks_256.translated.jsonl"))}
    qa = [r for r in read_jsonl(os.path.join(ROOT, a.bank)) if r["chunk_id"] in chunks]

    # ---- judge cases (English answers)
    jcases = []
    for r in rnd.sample(qa, min(a.n_judge, len(qa))):
        ans = r["answer"]["en"]
        jcases.append(("clean", r, ans))
        for name, f in (("number_changed", m_num), ("numbers_swapped", m_swap), ("comparator_flipped", m_cmp_en),
                        ("negation_removed", m_neg_en), ("sentence_dropped", m_drop_sentence)):
            mt = f(ans, rnd)
            if mt and mt != ans:
                jcases.append((name, r, mt))
    # ---- meaning-check cases (translations that pass the rule checks)
    qcases = []
    for lang in ("km", "lo", "vi"):
        ok = [c for c in chunks.values() if c.get(f"text_{lang}") and not check(c["text_en"], c[f"text_{lang}"], lang, False)[0]]
        for c in rnd.sample(ok, min(a.n, len(ok))):
            tr = c[f"text_{lang}"]
            qcases.append(("clean", lang, c, tr))
            for name, f in (("number_changed", m_num), ("numbers_swapped", m_swap), ("comparator_flipped", m_cmp_sym),
                            ("negation_removed", m_neg_tr(lang)), ("line_dropped", m_drop_line)):
                mt = f(tr, rnd)
                if mt and mt != tr:
                    qcases.append((name, lang, c, mt))
    print(f"judge cases {len(jcases)}, meaning-check cases {len(qcases)}")

    os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")
    import generate_qa as G
    import audit as A
    from translate_chunks import Model
    from pipeline.common import env
    m = Model(os.path.join(env("models_dir"), "Gemma-SEA-LION-v4-27B-IT"), 12288, quant=a.quant)

    users = [G.chunk_block(chunks[r["chunk_id"]], context=False) + "\n\nItems:\n" + json.dumps(
        [{"id": 0, "question": r["question"]["en"], "paraphrases": r["paraphrases"]["en"], "answer": ans}],
        ensure_ascii=False, indent=0) for _, r, ans in jcases]
    outs = m.gen_json(G.JUDGE_SYSTEM, users, G.JUDGE_SCHEMA, 600)
    res = []
    for (name, r, ans), (o,) in zip(jcases, outs):
        v = ((o or {}).get("verdicts") or [{}])[0]
        res.append({"checker": "judge", "mutation": name, "id": r["qa_id"], "text": ans,
                    "supported": v.get("supported", "invalid"), "flagged": v.get("supported") != "yes",
                    "reason": v.get("reason", "")})
    for lang in ("km", "lo", "vi"):
        cs = [x for x in qcases if x[1] == lang]
        outs = A.qe_run(m, lang, [f"English:\n{c['text_en']}\n\n{A.LANGS[lang][1]} translation:\n{tr}" for _, _, c, tr in cs])
        for (name, _, c, tr), o in zip(cs, outs):
            res.append({"checker": f"meaning_{lang}", "mutation": name, "id": c["chunk_id"], "lang": lang,
                        "en": c["text_en"], "tr": tr, "severity": o["severity"],
                        "flagged": o["severity"] == "major", "flagged_any": o["severity"] in ("minor", "major"),
                        "rule_flagged": bool(check(c["text_en"], tr, lang, False)[0]), "errors": o["errors"][:3]})
    with open(os.path.join(D, "results.jsonl"), "w", encoding="utf-8") as f:
        for x in res:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")

    agg = collections.defaultdict(lambda: collections.Counter())
    for x in res:
        s = agg[(x["checker"], x["mutation"])]
        s["n"] += 1
        s["flag"] += x["flagged"]
        s["any"] += x.get("flagged_any", x["flagged"])
        s["rule"] += x.get("rule_flagged", False)
    L = ["# Checker mutation test", "", f"Bank `{a.bank}`, {a.n_judge} Q&A items, {a.n} chunks per language, seed 0. A checker should "
         "flag every mutated case and none of the clean ones (the `clean` row is the false-alarm rate).", "",
         "| checker | error injected | n | flagged (judge: not 'yes'; meaning: major) | meaning: minor or major | rule checks |",
         "|---|---|---|---|---|---|"]
    for (ck, mu), s in sorted(agg.items(), key=lambda x: (x[0][0], x[0][1] != "clean", x[0][1])):
        n = s["n"]
        rule = f"{100 * s['rule'] / n:.0f}%" if ck != "judge" else "-"
        anyf = f"{100 * s['any'] / n:.0f}%" if ck != "judge" else "-"
        L.append(f"| {ck} | {mu} | {n} | {100 * s['flag'] / n:.0f}% | {anyf} | {rule} |")
    L += ["", "Judge rows: the item's English answer was mutated, the excerpt is the real chunk. Meaning rows: the "
          "chunk translation was mutated; the rule-check column is translate_chunks.check() on the same text "
          "(including the comparator and number-order checks added on 2026-12-10)."]
    open(os.path.join(D, "report.md"), "w", encoding="utf-8").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
