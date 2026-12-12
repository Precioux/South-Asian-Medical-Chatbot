#!/usr/bin/env python
"""COMET scores for the audit's back-translations (src = translation, mt = back-translation, ref = English).
It runs in its own env because unbabel-comet pins its own torch; audit.py --part report picks the scores up.

    <comet python> -m offline.checkers.audit_comet      -> out/offline/audit/comet.json {key: score}
"""
import os

from offline.common import OUT, env, read_json, read_jsonl, write_json

D = os.path.join(OUT, "audit")


def main():
    os.environ["HF_HOME"] = env("hf_shared_cache")                  # wmt22-comet-da + xlm-roberta-large
    path = os.path.join(D, "comet.json")
    done = read_json(path, {})
    todo = [r for r in read_jsonl(os.path.join(D, "bt.jsonl")) if r["key"] not in done]
    print(len(todo), "to score", flush=True)
    if todo:
        from comet import download_model, load_from_checkpoint
        model = load_from_checkpoint(download_model("Unbabel/wmt22-comet-da"))
        out = model.predict([{"src": r["tr"], "mt": r["bt"], "ref": r["en"]} for r in todo], batch_size=64, gpus=1,
                            progress_bar=False)
        done.update({r["key"]: round(float(s), 4) for r, s in zip(todo, out.scores)})
        write_json(path, done, indent=None)
    print("wrote", path, len(done))


if __name__ == "__main__":
    main()
