#!/usr/bin/env python
"""Numbers for the offline-mode report (out/offline/report_data.json), recomputed from the saved outputs, so every
before/after figure in the report is reproducible. CPU only.   python offline/report_data.py

Sections (each skipped if its inputs are missing):
  model_choice      __USERNAME__'s EN->km/lo/vi test of 8 systems on 100 chunks (reverse_mt_results.json)
  script_mask       foreign-script letters in the first 20 chunks: no mask (out/offline/_tests/translate_test_nomask)
                    vs the final cache
  redo              content checks on the translations before the redo (cache.<lang>.redo_backup.jsonl: the
                    previous-chunk context was in the prompt) vs the final ones, same chunks
  normalisation     unit / digit checks on the raw model output vs the normalised text
  final_chunks      check pass rates of all chunk translations
  qa_copy_bug       Q&A translation first-pass failures with JSON in = JSON out (tr.km.copybug) vs plain-text items
  qa_funnel         generated -> kept Q&A items, step by step
  qa_final          Q&A translation check pass rates
  audit             back-translation chrF++ / COMET distributions, yes/no consistency
"""
import collections, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from translate_chunks import check, foreign_letters, normalise, read_jsonl  # noqa: E402

O = os.path.join(ROOT, "out", "offline")
LANGS = ("km", "lo", "vi")
CHECKS = ["numbers", "units", "negation", "drugs", "script", "foreign_script", "loop", "cut_off", "too_short",
          "added_content"]


def rj(p):
    return read_jsonl(p) if os.path.exists(p) else []


def by_id(rows, key="chunk_id"):
    return {r[key]: r for r in rows}


def main():
    out = {}
    src = by_id(read_jsonl(os.path.join(ROOT, "out", "pipeline", "stage4_chunk", "chunks_256.jsonl")))

    # model choice
    p = "/scratch/__USERNAME__/ml/out/reverse_mt_results.json"
    if os.path.exists(p):
        sc = json.load(open(p))["scores"]
        out["model_choice"] = [{k: s.get(k) for k in ("system", "lang", "n", "all_ok", "num_ok", "num_total",
                                                       "num_spurious", "unit_ok", "unit_total", "loops")}
                               | {"bt_chrf": s.get("bt_chrf") or s.get("chrf"), "raw": {k: v for k, v in s.items()
                                  if "chrf" in k.lower() or "comet" in k.lower()}} for s in sc]

    # script mask
    nm = {l: by_id(rj(os.path.join(O, "_tests", "translate_test_nomask", f"cache.{l}.jsonl"))) for l in LANGS}
    fin = {l: by_id(rj(os.path.join(O, "translate", f"cache.{l}.jsonl"))) for l in LANGS}
    if any(nm.values()):
        out["script_mask"] = {}
        for l in LANGS:
            ids = [i for i in nm[l] if i in fin[l]]
            out["script_mask"][l] = {"chunks": len(ids),
                                     "before": sum(foreign_letters(nm[l][i]["text"], l) > 0 for i in ids),
                                     "after": sum(foreign_letters(fin[l][i]["text"], l) > 0 for i in ids),
                                     "letters_before": sum(foreign_letters(nm[l][i]["text"], l) for i in ids)}

    # redo (previous-chunk context removed, stricter prompt)
    out["redo"] = {}
    for l in LANGS:
        bk = rj(os.path.join(O, "translate", f"cache.{l}.redo_backup.jsonl"))
        first = {}
        for r in bk:                                      # the first backup of each chunk = the original translation
            first.setdefault(r["chunk_id"], r)
        ids = [i for i in first if i in fin[l]]
        before, after = collections.Counter(), collections.Counter()
        for i in ids:
            en = src[i]["text_en"]
            before.update(check(en, normalise(en, first[i]["text"], l), l, False)[0])
            after.update(check(en, normalise(en, fin[l][i]["text"], l), l, False)[0])
        out["redo"][l] = {"chunks": len(ids), "before": dict(before), "after": dict(after)}

    # normalisation + final chunk checks
    out["normalisation"], out["final_chunks"] = {}, {}
    for l in LANGS:
        raw, norm = collections.Counter(), collections.Counter()
        ok_raw = ok_norm = 0
        for i, r in fin[l].items():
            en = src[i]["text_en"]
            f1 = check(en, r["text"], l, "cut_off" in r["fails"])[0]
            f2 = check(en, normalise(en, r["text"], l), l, "cut_off" in r["fails"])[0]
            raw.update(f1); norm.update(f2); ok_raw += not f1; ok_norm += not f2
        out["normalisation"][l] = {"units_raw": raw["units"], "units_norm": norm["units"],
                                   "numbers_raw": raw["numbers"], "numbers_norm": norm["numbers"]}
        out["final_chunks"][l] = {"chunks": len(fin[l]), "all_pass": ok_norm, "pass_raw": ok_raw,
                                  "fails": {c: norm[c] for c in CHECKS}}
    dr = os.path.join(O, "digits_report.json")
    if os.path.exists(dr):
        out["digits"] = {k: v["stats"] for k, v in json.load(open(dr)).items()}
    nmr = os.path.join(O, "_tests", "translate_test_nomask", "chunks_256.translated.jsonl")

    # Q&A
    qd = os.path.join(O, "qa")
    gen, judge = by_id(rj(os.path.join(qd, "gen.jsonl"))), by_id(rj(os.path.join(qd, "judge.jsonl")))
    if gen:
        import generate_qa as G
        f = collections.Counter()
        for cid, g in gen.items():
            f["generated"] += len(g["items"]) + sum(g["dropped"].values())
            f["drop_evidence"] += g["dropped"].get("evidence", 0)
            f["drop_answer_number"] += g["dropped"].get("answer_number", 0)
            kept = G.kept_items(cid, gen, judge)
            v = judge.get(cid, {}).get("verdicts", {})
            for i, it in enumerate(g["items"]):
                d = v.get(str(i)) or v.get(i)
                if not d:
                    continue
                f["judge_unsupported"] += d["supported"] != "yes"
                f["judge_not_self_contained"] += d["supported"] == "yes" and not d["self_contained"]
                f["judge_not_useful"] += d["supported"] == "yes" and d["self_contained"] and not d["useful"]
                f["paraphrases_rejected"] += sum(1 for x in (d.get("paraphrases_ok") or []) if not x)
            f["after_judge"] += len(kept)
            f["chunks"] += 1
            f["chunks_no_item"] += not g["items"]
        types = collections.Counter(it["type"] for g in gen.values() for it in g["items"])
        rep = os.path.join(qd, "report.json")
        out["qa_funnel"] = dict(f) | {"build": json.load(open(rep)) if os.path.exists(rep) else {},
                                     "types_generated": dict(types)}
    cb = rj(os.path.join(O, "_tests", "tr.km.copybug.jsonl"))
    trk = rj(os.path.join(qd, "tr.km.jsonl"))
    if cb:
        def first_fail_rate(rows):
            n = bad = fb = 0
            for r in rows:
                for x in r["items"].values():
                    n += 1
                    bad += bool(x.get("first_fails", x["fails"] if not x.get("fallback") else ["fallback"]))
                    fb += bool(x.get("fallback"))
            return {"items": n, "first_pass_fail": bad, "fallback": fb}
        out["qa_copy_bug"] = {"before": first_fail_rate(cb), "after": first_fail_rate(trk)}
    out["qa_final"] = {}
    for l in LANGS:
        rows = rj(os.path.join(qd, f"tr.{l}.jsonl"))
        c, n, ok, fb = collections.Counter(), 0, 0, 0
        for r in rows:
            for x in r["items"].values():
                n += 1; ok += not x["fails"]; fb += bool(x.get("fallback")); c.update(x["fails"])
        if n:
            out["qa_final"][l] = {"items": n, "all_pass": ok, "fallback": fb, "fails": dict(c)}

    # audit
    ad = os.path.join(O, "audit")
    bt = rj(os.path.join(ad, "bt.jsonl"))
    if bt:
        comet = json.load(open(os.path.join(ad, "comet.json"))) if os.path.exists(os.path.join(ad, "comet.json")) else {}
        a = collections.defaultdict(lambda: {"chrf": [], "comet": [], "numbers_lost": 0})
        for r in bt:
            kind = r["key"].split("|")[0].replace("qa_p0", "qa_p").replace("qa_p1", "qa_p")
            k = f"{r['lang']}|{kind}"
            a[k]["chrf"].append(r["chrf"])
            if r["key"] in comet:
                a[k]["comet"].append(comet[r["key"]])
            a[k]["numbers_lost"] += bool(r["bt_missing_numbers"])
        out["audit_bt"] = a
    qe = rj(os.path.join(ad, "qe.jsonl"))
    if qe:
        out["audit_qe"] = {l: dict(collections.Counter(r["severity"] for r in qe if r["lang"] == l)) for l in LANGS}
        out["audit_qe_by_kind"] = {f"{l}|{k}": dict(collections.Counter(
            r["severity"] for r in qe if r["lang"] == l and r["key"].split("|")[0].rstrip("01") == k))
            for l in LANGS for k in ("chunk", "qa_q", "qa_p", "qa_a")}
        out["audit_qe_major_examples"] = [r for r in qe if r["severity"] == "major"][:30]
    cpath = os.path.join(ad, "qe_canaries.json")
    if os.path.exists(cpath):
        out["audit_qe_canaries"] = json.load(open(cpath, encoding="utf-8"))
    ab = os.path.join(ad, "ablation_context.json")
    if os.path.exists(ab):
        out["ablation_context"] = json.load(open(ab))
    cons = rj(os.path.join(ad, "consistency.jsonl"))
    if cons:
        out["audit_consistency"] = {"checked": len(cons), "inconsistent": sum(not r["consistent"] for r in cons),
                                    "examples": [r for r in cons if not r["consistent"]][:10]}
    json.dump(out, open(os.path.join(O, "report_data.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote", os.path.join(O, "report_data.json"), "sections:", list(out))


if __name__ == "__main__":
    main()
