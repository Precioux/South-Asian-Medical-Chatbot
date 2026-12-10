#!/usr/bin/env python
"""SEA-LION translations of the expert questions and their English rewordings into km/lo/vi (test queries only).
    <medbot python> offline/translate_expert.py --quant fp8   (after reword_expert.py; before validate_expert.py)
 -> out/offline/validation/queries.json["sealion"][english text][lang]

Why both NLLB and SEA-LION: the expert file has only English and Khmer, so Lao / Vietnamese queries must be machine
translated. NLLB is weaker and its wording differs from the bank (pessimistic). SEA-LION also translated the bank, so
its queries share the bank's word choices (optimistic). Real users are likely between the two.
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from expert_common import expert_questions, rj, wj  # noqa: E402

SYSTEM = ("Translate the health worker's question from English into {lang}, as a {lang}-speaking doctor or nurse "
          "would ask it. Output only the translation. Keep numbers as written (Western digits), and keep drug names "
          "and abbreviations (e.g. GCS, SpO2, IV, CT) in Latin spelling.")
NAMES = {"km": "Khmer", "lo": "Lao", "vi": "Vietnamese"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quant", default=None)
    a = ap.parse_args()
    from translate_chunks import Model
    from pipeline.common import env
    q = rj("queries.json") or {"nllb": {}}
    rw = {r["id"]: r["rewordings"] for r in (rj("rewordings.json") or {"items": []})["items"]}
    src = sorted({x["en"] for x in expert_questions()} | {t for d in rw.values() for t in d.values()})
    sl = q.setdefault("sealion", {})
    todo = [t for t in src if len(sl.get(t, {})) < 3]
    if todo:
        m = Model(os.path.join(env("models_dir"), "Gemma-SEA-LION-v4-27B-IT"), 4096, gpu_mem=0.85, quant=a.quant)
        for l, name in NAMES.items():
            outs = m.gen(m.prompts(SYSTEM.format(lang=name), todo), [200] * len(todo), script=l)
            for t, o in zip(todo, outs):
                sl.setdefault(t, {})[l] = o[0][0].strip().split("\n")[0].strip()
    wj("queries.json", q)
    print(f"SEA-LION translations: {len(sl)} English texts x 3 languages")
    for t in src[:2]:
        print(t, "->", sl[t])


if __name__ == "__main__":
    main()
