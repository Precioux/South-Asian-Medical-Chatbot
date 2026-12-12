#!/usr/bin/env python
"""Do the checkers catch real errors? A mutation test: known errors are injected into texts that passed every check,
and we count how often each checker flags them. The unchanged texts give the false-alarm rate.

  --part translation   chunk translations: the rule checks (checkers/checks.py) and the meaning check (audit.py), per language.
                       Injected: a number changed, two numbers swapped, a comparator flipped, a negation removed, a
                       line dropped.
  --part judge         English answers of the bank: the Q&A judge (generate_qa.py), one item per prompt with the real
                       chunk as excerpt. Injected: the same, with a sentence dropped instead of a line.

This is how the comparator and number-order checks were chosen. Caveat: the same model writes and checks, so a high
catch rate does not rule out errors it is systematically blind to.

    <vLLM python> -m offline.checkers.mutation_test --part translation --quant fp8
    <vLLM python> -m offline.checkers.mutation_test --part judge --quant fp8
-> out/offline/checker_test/results.<part>.jsonl, report.md (both parts)
"""
import argparse, collections, json, os, random, re

from offline.common import CHUNKS, LANGS, LLM, OUT, QA_RAW, read_jsonl, write_jsonl, write_text
from offline.checkers.checks import check
from mt_safety_test import TGT_NEG

D = os.path.join(OUT, "checker_test")
NUM = re.compile(r"(?<![\d.])\d+(?:\.\d+)?")
EN_CMP = [("at least", "more than"), ("or more", "or less"), ("more than", "less than"), ("less than", "more than"),
          ("greater than", "less than"), ("below", "above"), ("above", "below"), ("≥", "<"), ("≤", ">"), (">", "<"),
          ("<", ">")]
EN_NEG = [("Do not ", "Do "), ("do not ", "do "), ("does not ", "does "), ("should not ", "should "),
          ("is not ", "is "), ("are not ", "are "), ("cannot ", "can "), ("never ", "always "), ("Never ", "Always "),
          ("Avoid ", "Use "), ("avoid ", "use "), ("not ", "")]


# ---------------------------------------------------------------- mutations: text -> mutated text or None
def number_changed(t, rnd):
    ns = list(NUM.finditer(t))
    if not ns:
        return None
    m = rnd.choice(ns)
    v = m.group()
    return t[:m.start()] + (str(int(float(v) * 10)) if "." not in v else v.replace(".", "")) + t[m.end():]


def numbers_swapped(t, rnd):
    ns = list(NUM.finditer(t))
    pairs = [(a, b) for a in ns for b in ns if a.start() < b.start() and a.group() != b.group()]
    if not pairs:
        return None
    a, b = rnd.choice(pairs)
    return t[:a.start()] + b.group() + t[a.end():b.start()] + a.group() + t[b.end():]


def comparator_flipped_en(t, rnd):
    return next((t.replace(x, y, 1) for x, y in EN_CMP if x in t), None)


def comparator_flipped_symbol(t, rnd):
    for x, y in (("≥", "≤"), ("≤", "≥"), (">", "<"), ("<", ">")):
        if x in re.sub(r"</?[a-zA-Z][^<>]{0,20}>", "", t):
            return re.sub(re.escape(x) + r"(?![a-zA-Z/])", y, t, count=1)
    return None


def negation_removed_en(t, rnd):
    return next((t.replace(x, y, 1) for x, y in EN_NEG if x in t), None)


def negation_remover(lang):
    def f(t, rnd):
        ms = list(TGT_NEG[LANGS[lang][0]].finditer(t))
        if not ms:
            return None
        m = rnd.choice(ms)
        return t[:m.start()] + t[m.end():]
    return f


def line_dropped(t, rnd):
    ls = t.split("\n")
    idx = [i for i, l in enumerate(ls) if len(l.strip()) > 20]
    if len(idx) < 3:
        return None
    i = rnd.choice(idx)
    return "\n".join(ls[:i] + ls[i + 1:])


def sentence_dropped(t, rnd):
    ss = re.split(r"(?<=[.;])\s+", t.strip())
    if len(ss) < 2:
        return None
    i = rnd.randrange(len(ss))
    return " ".join(ss[:i] + ss[i + 1:])


def cases(texts, mutations, rnd):
    """-> (mutation name, source, text): every source unchanged plus each mutation that applies to it."""
    out = []
    for src, t in texts:
        out.append(("clean", src, t))
        for name, f in mutations:
            mt = f(t, rnd)
            if mt and mt != t:
                out.append((name, src, mt))
    return out


# ---------------------------------------------------------------- parts
def test_translation(m, n, rnd):
    from offline.checkers.audit import meaning_check
    chunks = read_jsonl(CHUNKS)
    res = []
    for lang in LANGS:
        ok = [c for c in chunks if c.get(f"text_{lang}") and not check(c["text_en"], c[f"text_{lang}"], lang)[0]]
        cs = cases([(c, c[f"text_{lang}"]) for c in rnd.sample(ok, min(n, len(ok)))],
                   [("number_changed", number_changed), ("numbers_swapped", numbers_swapped),
                    ("comparator_flipped", comparator_flipped_symbol), ("negation_removed", negation_remover(lang)),
                    ("line_dropped", line_dropped)], rnd)
        for (name, c, tr), o in zip(cs, meaning_check(m, lang, [(c["text_en"], tr) for _, c, tr in cs])):
            res.append({"checker": f"meaning_{lang}", "mutation": name, "id": c["chunk_id"], "en": c["text_en"], "tr": tr,
                        "severity": o["severity"], "flagged": o["severity"] == "major",
                        "flagged_any": o["severity"] in ("minor", "major"),
                        "rule_flagged": bool(check(c["text_en"], tr, lang)[0]), "errors": o["errors"][:3]})
    return res


def test_judge(m, n, rnd):
    from offline.generation import generate_qa as G
    chunks = {c["chunk_id"]: c for c in read_jsonl(CHUNKS)}
    qa = [r for r in read_jsonl(QA_RAW) if r["chunk_id"] in chunks]
    cs = cases([(r, r["answer"]["en"]) for r in rnd.sample(qa, min(n, len(qa)))],
               [("number_changed", number_changed), ("numbers_swapped", numbers_swapped),
                ("comparator_flipped", comparator_flipped_en), ("negation_removed", negation_removed_en),
                ("sentence_dropped", sentence_dropped)], rnd)
    users = [G.chunk_block(chunks[r["chunk_id"]]) + "\n\nItems:\n" + json.dumps(
        [{"id": 0, "question": r["question"]["en"], "paraphrases": r["paraphrases"]["en"], "answer": ans}],
        ensure_ascii=False, indent=0) for _, r, ans in cs]
    res = []
    for (name, r, ans), (o,) in zip(cs, m.gen_json(G.JUDGE_SYSTEM, users, G.JUDGE_SCHEMA, 600)):
        v = ((o or {}).get("verdicts") or [{}])[0]
        res.append({"checker": "judge", "mutation": name, "id": r["qa_id"], "text": ans,
                    "supported": v.get("supported", "invalid"), "flagged": v.get("supported") != "yes",
                    "reason": v.get("reason", "")})
    return res


def report():
    agg = collections.defaultdict(collections.Counter)
    for part in ("translation", "judge"):
        for x in read_jsonl(os.path.join(D, f"results.{part}.jsonl")):
            s = agg[(x["checker"], x["mutation"])]
            s["n"] += 1
            s["flag"] += x["flagged"]
            s["any"] += x.get("flagged_any", x["flagged"])
            s["rule"] += x.get("rule_flagged", False)
    L = ["# Checker mutation test", "", "Share of cases flagged. A checker should flag every mutated case and none of the "
         "clean ones (the `clean` row is the false-alarm rate). Judge: flagged = not 'yes'. Meaning check: flagged = "
         "major. Rule checks = checks.check() on the same mutated translation.", "",
         "| checker | error injected | n | flagged | meaning: minor or major | rule checks |", "|---|---|---|---|---|---|"]
    for (ck, mu), s in sorted(agg.items(), key=lambda x: (x[0][0], x[0][1] != "clean", x[0][1])):
        pct = lambda k: f"{100 * s[k] / s['n']:.0f}%" if ck != "judge" else "-"
        L.append(f"| {ck} | {mu} | {s['n']} | {100 * s['flag'] / s['n']:.0f}% | {pct('any')} | {pct('rule')} |")
    write_text(os.path.join(D, "report.md"), L)
    print("\n".join(L))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--part", choices=["translation", "judge"], required=True)
    ap.add_argument("--quant", default=None)
    ap.add_argument("--n", type=int, default=None, help="chunks per language (150) or bank items (500): comparator and "
                    "negation mutations apply to only ~5-10%% of answers, so the judge needs more")
    ap.add_argument("--redo", action="store_true", help="rerun even if results.<part>.jsonl exists")
    a = ap.parse_args()
    path = os.path.join(D, f"results.{a.part}.jsonl")
    if a.redo or not os.path.exists(path):
        rnd, m = random.Random(0), LLM(quant=a.quant)
        res = test_translation(m, a.n or 150, rnd) if a.part == "translation" else test_judge(m, a.n or 500, rnd)
        write_jsonl(path, res)
    report()


if __name__ == "__main__":
    main()
