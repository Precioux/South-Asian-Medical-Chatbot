#!/usr/bin/env python
"""Ablation for the report: does the previous-chunk context cause added content, and does the "stop where the text
stops" rule help? Random chunks (seed 1, NOT selected for failing), three prompt variants, everything else identical
(section + term list, script mask, greedy, fp8):
  A  previous chunk's text in the user message + old system prompt (no stop rule)       [first full run]
  B  no previous chunk text + old system prompt (no stop rule)
  C  no previous chunk text + stop rule                                                   [final]
    <medbot python> offline/ablation_context.py --quant fp8 [--n 150]  -> out/offline/audit/ablation_context.json
"""
import argparse, collections, json, os, random, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import translate_chunks as T  # noqa: E402
from pipeline.common import env  # noqa: E402

STOP = ("Translate only that text and stop where it stops: if it ends in the middle of a sentence, table, list or "
        "flowchart, end your translation at the same point; never complete or extend it, never add rows, steps or "
        "numbers.")
NEW_CTX = "The user message gives the guideline section as context (do not translate it) and a term list for this section"
OLD_CTX = ("The user message gives the guideline section and the text just before this excerpt as context (do not "
           "translate the context), and a term list for this section")


def system(variant, lang):
    s = T.SYSTEM.format(lang=lang)
    if variant in ("A", "B"):
        s = s.replace(" " + STOP, "")
        assert STOP not in s
    if variant == "A":
        s = s.replace(NEW_CTX, OLD_CTX)
        assert OLD_CTX in s
    return s


def user(c, prev, terms, variant):
    msg = T.user_msg(c, None, terms)
    if variant == "A" and prev:
        head, rest = msg.split("\n\n", 1)
        msg = head + "\n\nText just before this excerpt: ..." + prev[-500:] + "\n\n" + rest
    return msg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=150)
    ap.add_argument("--quant", default=None)
    a = ap.parse_args()
    chunks = T.read_jsonl(os.path.join(ROOT, "out", "pipeline", "stage4_chunk", "chunks_256.jsonl"))
    prev = {}
    for p_, c in zip([None] + chunks[:-1], chunks):
        if p_ and p_["section_number"] == c["section_number"]:
            prev[c["chunk_id"]] = p_["text_en"]
    sample = random.Random(1).sample(chunks, a.n)
    D = os.path.join(ROOT, "out", "offline", "translate")
    os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")
    m = T.Model(os.path.join(env("models_dir"), "Gemma-SEA-LION-v4-27B-IT"), 12288, quant=a.quant)
    res = {}
    for lang in T.LANGS:
        terms = json.load(open(os.path.join(D, f"terms.{lang}.json"), encoding="utf-8"))
        for v in "ABC":
            ps = m.prompts(system(v, T.LANGS[lang][1]),
                           [user(c, prev.get(c["chunk_id"]), terms.get(str(c["section_number"]), []), v) for c in sample])
            outs = m.gen(ps, [m.budget(c["text_en"]) for c in sample], script=lang)
            cnt, ratio = collections.Counter(), []
            for c, ((txt, cut),) in zip(sample, outs):
                txt = T.normalise(c["text_en"], txt, lang)
                cnt.update(T.check(c["text_en"], txt, lang, cut)[0])
                ratio.append(len(txt) / max(1, len(c["text_en"])))
            res[f"{lang}|{v}"] = {"n": len(sample), "fails": dict(cnt), "mean_len_ratio": sum(ratio) / len(ratio)}
            T.log(f"ablation {lang} {v}: {dict(cnt)}")
    json.dump(res, open(os.path.join(ROOT, "out", "offline", "audit", "ablation_context.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
