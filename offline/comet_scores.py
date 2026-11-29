#!/usr/bin/env python
"""COMET (Unbabel/wmt22-comet-da) for the back-translation sample of offline/audit.py: src = translation,
mt = back-translation, ref = English original. Runs in its own env (`bt`: unbabel-comet pins its own torch), so the
vLLM env is untouched.   <bt python> offline/comet_scores.py   -> out/offline/audit/comet.json {key: score}"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "out", "offline", "audit")


def main():
    os.environ.setdefault("HF_HOME", "/scratch/__USERNAME__/hf_cache")         # wmt22-comet-da + xlm-roberta-large there
    rows = [json.loads(l) for l in open(os.path.join(D, "bt.jsonl"), encoding="utf-8") if l.strip()]
    out_p = os.path.join(D, "comet.json")
    done = json.load(open(out_p)) if os.path.exists(out_p) else {}
    todo = [r for r in rows if r["key"] not in done]
    print(len(todo), "to score", flush=True)
    if todo:
        from comet import download_model, load_from_checkpoint
        cm = load_from_checkpoint(download_model("Unbabel/wmt22-comet-da"))
        o = cm.predict([{"src": r["tr"], "mt": r["bt"], "ref": r["en"]} for r in todo], batch_size=64, gpus=1,
                       progress_bar=False)
        done.update({r["key"]: round(float(s), 4) for r, s in zip(todo, o.scores)})
        json.dump(done, open(out_p, "w"))
    print("wrote", out_p, len(done))


if __name__ == "__main__":
    main()
