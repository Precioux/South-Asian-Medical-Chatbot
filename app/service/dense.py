"""Neural search parts (step 2): BGE-M3 vectors and the bge-reranker-v2-m3 cross-encoder, as in the team's offline
search (offline/search_eval.py: normalized SentenceTransformer embeddings; CrossEncoder, max_length 384, sigmoid).

Vectors for every bank wording, answer and chunk are computed once (scripts/embed_index.py) and stored in
data/dense/<model>/ as texts.json + vectors.npy (float16, L2-normalised). At run time only the user's question is
encoded, and the reranker scores 5 candidates. Models are loaded lazily and never pickled with the index.

Runs on CPU (any machine), Apple GPU (mps) or CUDA. Needs: torch, sentence-transformers.
"""
import json
import os

import numpy as np

ENCODER = os.environ.get("FG_ENCODER", "BAAI/bge-m3")
RERANKER = os.environ.get("FG_RERANKER", "BAAI/bge-reranker-v2-m3")


def pick_device():
    try:
        import torch
        if torch.cuda.is_available():
            return "cuda"
        if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
            return "mps"
    except ImportError:
        pass
    return "cpu"


def store_dir(data_dir, model=ENCODER):
    return os.path.join(data_dir, "dense", model.replace("/", "__"))


class Dense:
    def __init__(self, data_dir, model=ENCODER, reranker=RERANKER, encoder_obj=None, reranker_obj=None):
        d = store_dir(data_dir, model)
        with open(os.path.join(d, "texts.json"), encoding="utf-8") as f:
            texts = json.load(f)
        self.row = {t: k for k, t in enumerate(texts)}
        self.V = np.load(os.path.join(d, "vectors.npy")).astype(np.float32)
        self.model_name, self.reranker_name = model, reranker
        self._enc, self._rr = encoder_obj, reranker_obj   # injected objects are used by the tests

    def __getstate__(self):          # keep the models out of the pickled index
        s = dict(self.__dict__)
        s["_enc"] = s["_rr"] = None
        return s

    # ---------------------------------------------------------------- stored vectors
    def vec(self, texts):
        missing = [t for t in texts if t not in self.row]
        if missing:
            raise KeyError(f"{len(missing)} texts have no stored vector (rerun scripts/embed_index.py), "
                           f"e.g. {missing[0][:80]!r}")
        return self.V[[self.row[t] for t in texts]]

    # ---------------------------------------------------------------- models
    def encoder(self):
        if self._enc is None:
            from sentence_transformers import SentenceTransformer
            self._enc = SentenceTransformer(self.model_name, device=pick_device())
        return self._enc

    def reranker(self):
        if self._rr is None:
            from sentence_transformers import CrossEncoder
            self._rr = CrossEncoder(self.reranker_name, device=pick_device(), max_length=384)
        return self._rr

    def encode(self, queries):
        """Stored vector when the exact text was embedded (bank wordings), else the model."""
        out = np.zeros((len(queries), self.V.shape[1]), dtype=np.float32)
        todo = [k for k, q in enumerate(queries) if q not in self.row]
        for k, q in enumerate(queries):
            if q in self.row:
                out[k] = self.V[self.row[q]]
        if todo:
            e = self.encoder().encode([queries[k] for k in todo], normalize_embeddings=True, convert_to_numpy=True,
                                      batch_size=32, show_progress_bar=False)
            out[todo] = e
        return out

    def rerank(self, query, candidates):
        """Sigmoid relevance of (query, candidate text) pairs."""
        if not candidates:
            return np.zeros(0)
        rr = self.reranker()
        pairs = [(query, c) for c in candidates]
        try:
            import torch
        except ImportError:                   # stand-in reranker in the tests: already returns probabilities
            return np.asarray(rr.predict(pairs), dtype=np.float32)
        try:
            s = rr.predict(pairs, activation_fn=torch.nn.Sigmoid(), show_progress_bar=False)
        except TypeError:                     # older sentence-transformers: raw logits
            s = 1 / (1 + np.exp(-np.asarray(rr.predict(pairs, show_progress_bar=False))))
        return np.asarray(s, dtype=np.float32)
