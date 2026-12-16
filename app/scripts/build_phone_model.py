#!/usr/bin/env python3
"""Put the search model on the phone (run on the computer once; run_mac.sh does it with PHONE=1).

    python scripts/build_phone_model.py            # download, publish for the app, check
    python scripts/build_phone_model.py --check 0  # download and publish only

1. Downloads compressed BGE-M3 (Xenova/bge-m3: onnx/model_quantized.onnx, 570 MB, plus its tokenizer and config) and
   transformers.js 3.8.1, the library that runs it in the phone's browser (3 files, 22 MB). Saved in data/phone_model.
2. Publishes them for the app: web/models/bge-m3/ and web/vendor/transformers/. The model file is cut into 32 MB
   parts, so the phone downloads it piece by piece and a dropped connection only repeats one part.
   web/models/manifest.json lists every file, its size and the version the app compares.
3. Checks the compressed model against the full BGE-M3 (the bank's vectors in data/dense were made with the full
   model): cosine between the two vectors of the same wordings, per language, and the time per question on this
   computer. Writes eval/phone_model_check.json.

Then: python scripts/eval_offline.py --modes phone   (the offline test exactly as on the phone)
      python scripts/build_offline_pack.py           (packs + the bank's vectors for the phone)
"""
import argparse, hashlib, json, os, shutil, sys, time

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from service import phone as PH  # noqa: E402

PART = 32 * 1024 * 1024
WEB_MODEL = os.path.join(PH.WEB, "models", PH.MODEL_NAME)
WEB_TJS = os.path.join(PH.WEB, "vendor", "transformers")


def log(m):
    print(time.strftime("%H:%M:%S"), m, flush=True)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def download():
    from huggingface_hub import hf_hub_download
    os.makedirs(PH.MODEL_DIR, exist_ok=True)
    for f in PH.MODEL_FILES:
        p = os.path.join(PH.MODEL_DIR, f)
        if os.path.exists(p) and os.path.getsize(p) > 0:
            continue
        log(f"downloading {PH.MODEL_REPO}/{f}" + (" (570 MB)" if f.endswith(".onnx") else ""))
        hf_hub_download(PH.MODEL_REPO, f, local_dir=PH.MODEL_DIR)
    import requests
    os.makedirs(PH.TJS_DIR, exist_ok=True)
    for f, size in PH.TJS_FILES.items():
        p = os.path.join(PH.TJS_DIR, f)
        if os.path.exists(p) and os.path.getsize(p) == size:
            continue
        url = f"https://cdn.jsdelivr.net/npm/@huggingface/transformers@{PH.TJS_VERSION}/dist/{f}"
        log(f"downloading {url}")
        r = requests.get(url, timeout=120)
        r.raise_for_status()
        if len(r.content) != size:
            sys.exit(f"!! {f}: {len(r.content)} bytes, expected {size} (wrong file?)")
        open(p, "wb").write(r.content)
    log(f"model files in {PH.MODEL_DIR}, runtime in {PH.TJS_DIR}")


def publish():
    """Copy into web/ for the app; split the model; write the manifest."""
    entries = []
    shutil.rmtree(WEB_MODEL, ignore_errors=True)
    os.makedirs(os.path.join(WEB_MODEL, "onnx"), exist_ok=True)
    for f in PH.MODEL_FILES:
        src = os.path.join(PH.MODEL_DIR, f)
        url = f"models/{PH.MODEL_NAME}/{f}"
        if f == PH.ONNX_FILE:
            pdir = os.path.join(WEB_MODEL, f + ".parts")
            os.makedirs(pdir, exist_ok=True)
            parts = []
            with open(src, "rb") as fh:
                k = 0
                for b in iter(lambda: fh.read(PART), b""):
                    name = f"{k:03d}"
                    open(os.path.join(pdir, name), "wb").write(b)
                    parts.append({"url": f"{url}.parts/{name}", "bytes": len(b)})
                    k += 1
            entries.append({"url": url, "bytes": os.path.getsize(src), "sha256": sha256(src), "parts": parts,
                            "type": "application/octet-stream"})
        else:
            shutil.copy(src, os.path.join(WEB_MODEL, f))
            entries.append({"url": url, "bytes": os.path.getsize(src), "sha256": sha256(src),
                            "type": "application/json"})
    os.makedirs(WEB_TJS, exist_ok=True)
    for f in PH.TJS_FILES:
        src = os.path.join(PH.TJS_DIR, f)
        shutil.copy(src, os.path.join(WEB_TJS, f))
        entries.append({"url": f"vendor/transformers/{f}", "bytes": os.path.getsize(src), "sha256": sha256(src),
                        "type": "application/wasm" if f.endswith(".wasm") else "text/javascript"})
    v = hashlib.sha1(json.dumps([[e["url"], e["sha256"]] for e in entries]).encode()).hexdigest()[:12]
    man = {"v": v, "name": "BGE-M3 (int8)", "model": PH.MODEL_NAME, "repo": PH.MODEL_REPO, "dtype": "q8",
           "runtime": f"transformers.js {PH.TJS_VERSION}", "bytes": sum(e["bytes"] for e in entries), "files": entries}
    json.dump(man, open(os.path.join(PH.WEB, "models", "manifest.json"), "w"), indent=1)
    log(f"published for the app: {man['bytes'] / 1e6:.0f} MB in {sum(len(e.get('parts', [1])) for e in entries)} "
        f"downloads, version {v}")
    return man


def check(n=300):
    """Compressed model vs the full model's stored vectors of the same wordings."""
    from service.engine import load_corpus, wordings
    from service.offline import Store, lang_store_dir
    _, bank, _ = load_corpus()
    enc = PH.OnnxEncoder()
    rng = np.random.default_rng(0)
    out = {}
    for lang in ("en", "km", "lo", "vi"):
        d = lang_store_dir(os.path.join(HERE, "data"), lang)
        if not Store.exists(d):
            log(f"{lang}: no stored vectors yet (scripts/embed_offline.py): skipped")
            continue
        st = Store(d)
        ws = [w for r in bank for w in wordings(r, lang) if st.has(w)]
        pick = [ws[k] for k in rng.choice(len(ws), min(n, len(ws)), replace=False)]
        a, b = enc(pick), st.vec(pick)
        cos = (a * b).sum(1)
        out[lang] = {"n": len(pick), "mean": float(cos.mean()), "p05": float(np.quantile(cos, 0.05)),
                     "min": float(cos.min())}
        log(f"{lang}: compressed vs full model, cosine of the same wording: mean {cos.mean():.4f}, "
            f"5% below {np.quantile(cos, 0.05):.4f}, min {cos.min():.4f} ({len(pick)} wordings)")
    qs = ["adrenaline dose anaphylaxis adult", "Liều adrenaline cho sốc phản vệ ở người lớn là bao nhiêu?",
          "តើកម្រិតថ្នាំ adrenaline សម្រាប់ anaphylaxis ចំពោះមនុស្សពេញវ័យប៉ុន្មាន?"]
    enc1 = PH.OnnxEncoder(threads=1)
    ts = []
    for k in range(12):
        t0 = time.time()
        enc1([qs[k % len(qs)]], bs=1)
        ts.append(time.time() - t0)
    out["seconds_per_question_1_thread_this_computer"] = float(np.median(ts[2:]))
    log(f"one question on 1 thread of this computer: {np.median(ts[2:]) * 1000:.0f} ms (a phone is slower)")
    os.makedirs(os.path.join(HERE, "eval"), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, "eval", "phone_model_check.json"), "w"), indent=1)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", type=int, default=1)
    a = ap.parse_args()
    download()
    publish()
    if a.check:
        check()


if __name__ == "__main__":
    main()
