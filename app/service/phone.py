"""The search model on the phone: compressed BGE-M3 and the bank's vectors.

The phone answers offline the way the team planned (work plan, slide 3): embed the question, match it against the Q&A
bank, show the closest stored questions with their stored answers. Nothing is generated.

  model    Xenova/bge-m3 onnx/model_quantized.onnx: BAAI/bge-m3 exported to ONNX with int8 weights (570 MB, one
           download). The phone runs it in the browser with transformers.js 3.8.1 (onnxruntime-web, WebAssembly):
           CLS vector of the last layer, length 1, the same as BGE-M3's dense vector.
  vectors  every stored wording of the bank, computed once on the computer with the full model (data/dense), sent to
           the phone as int8 with one scale per vector (1 KB per wording, about 17 MB per language).
  score    an item's score = the highest cosine between the question and the item's wordings; the 5 best items with
           different answers are shown (service/offline.py, mode "model").

OnnxEncoder below is the phone's encoder in Python (same file, same tokenizer, same pooling), used by the checks and
the offline test on the computer.
"""
import os

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_REPO = "Xenova/bge-m3"
MODEL_NAME = "bge-m3"
MODEL_FILES = ("config.json", "tokenizer.json", "tokenizer_config.json", "onnx/model_quantized.onnx")
ONNX_FILE = "onnx/model_quantized.onnx"
TJS_VERSION = "3.8.1"
TJS_FILES = {"transformers.min.js": 888173, "ort-wasm-simd-threaded.jsep.mjs": 44484,
             "ort-wasm-simd-threaded.jsep.wasm": 21596019}
MODEL_DIR = os.path.join(HERE, "data", "phone_model", MODEL_NAME)        # downloaded model (not served)
TJS_DIR = os.path.join(HERE, "data", "phone_model", "transformers-" + TJS_VERSION)
WEB = os.path.join(HERE, "web")


# ---------------------------------------------------------------- vectors sent to the phone
def q8(V):
    """float vectors (rows) -> (int8 rows, float32 scale per row); row ~= int8 * scale."""
    V = np.asarray(V, dtype=np.float32)
    scale = np.abs(V).max(1) / 127.0
    scale[scale == 0] = 1.0
    I = np.clip(np.rint(V / scale[:, None]), -127, 127).astype(np.int8)
    return I, scale.astype(np.float32)


def dq8(I, scale):
    return I.astype(np.float32) * scale[:, None]


def vec_bytes(I, scale):
    """The phone's file: N*D int8, then N float32 scales (little endian). N*D is a multiple of 4 for D = 1024."""
    return I.astype(np.int8).tobytes() + scale.astype("<f4").tobytes()


def read_vec(buf, n, dim):
    I = np.frombuffer(buf, dtype=np.int8, count=n * dim).reshape(n, dim)
    s = np.frombuffer(buf, dtype="<f4", count=n, offset=n * dim)
    return I, s


def item_scores(qv, V, starts):
    """queries x items: the best wording of each item (wordings of one item are consecutive rows of V)."""
    return np.maximum.reduceat(np.asarray(qv, dtype=np.float32) @ V.T, starts, axis=1)


# ---------------------------------------------------------------- the phone's encoder, in Python
class OnnxEncoder:
    """BGE-M3 int8 (the phone's model file) with onnxruntime: tokenizer.json, CLS of the last layer, length 1."""

    def __init__(self, model_dir=MODEL_DIR, threads=0):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self.tok = Tokenizer.from_file(os.path.join(model_dir, "tokenizer.json"))
        self.tok.no_padding()
        self.tok.enable_truncation(512)
        self.pad = self.tok.token_to_id("<pad>")
        self.pad = 1 if self.pad is None else self.pad
        so = ort.SessionOptions()
        if threads:
            so.intra_op_num_threads = threads
        self.sess = ort.InferenceSession(os.path.join(model_dir, ONNX_FILE), so, providers=["CPUExecutionProvider"])
        self.inputs = {i.name for i in self.sess.get_inputs()}
        outs = [o.name for o in self.sess.get_outputs()]
        self.out = "last_hidden_state" if "last_hidden_state" in outs else outs[0]

    def __call__(self, texts, bs=32):
        texts = list(texts)
        out = np.zeros((len(texts), 1024), dtype=np.float32)
        order = sorted(range(len(texts)), key=lambda k: len(texts[k]))       # similar lengths together: less padding
        for b in range(0, len(order), bs):
            ks = order[b:b + bs]
            enc = self.tok.encode_batch([texts[k] for k in ks])
            L = max(len(e.ids) for e in enc)
            ids = np.full((len(ks), L), self.pad, dtype=np.int64)
            mask = np.zeros((len(ks), L), dtype=np.int64)
            for r, e in enumerate(enc):
                ids[r, :len(e.ids)] = e.ids
                mask[r, :len(e.ids)] = 1
            feed = {"input_ids": ids, "attention_mask": mask}
            if "token_type_ids" in self.inputs:
                feed["token_type_ids"] = np.zeros_like(ids)
            h = self.sess.run([self.out], {k: v for k, v in feed.items() if k in self.inputs})[0]
            v = h[:, 0, :].astype(np.float32)
            out[ks] = v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-12)
        return out


def encoder_available(model_dir=MODEL_DIR):
    if not os.path.exists(os.path.join(model_dir, ONNX_FILE)):
        return False
    try:
        import onnxruntime  # noqa: F401
        import tokenizers  # noqa: F401
        return True
    except ImportError:
        return False
