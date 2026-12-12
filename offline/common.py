"""Shared pieces of the offline pipeline: paths, small file helpers, the SEA-LION wrapper (vLLM) and the
embedding / reranking models (sentence-transformers). Heavy libraries are imported only inside the functions that need
them, because the scripts run in three different conda envs (vLLM, sentence-transformers, COMET)."""
import json, os, re, sys, time

OFFLINE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OFFLINE)
if ROOT not in sys.path:            # pipeline.common (part 1) and mt_safety_test live in the project root
    sys.path.insert(0, ROOT)
from pipeline.common import env, read_config  # noqa: E402

OUT = os.path.join(ROOT, "out", "offline")
CHUNKS = os.path.join(OUT, "chunks_256.translated.jsonl")
QA_RAW = os.path.join(OUT, "qa_bank.jsonl")              # generate_qa.py
QA = os.path.join(OUT, "qa_bank.clean.jsonl")            # clean_bank.py: the bank everything after it uses
SEARCH = os.path.join(OUT, "search")
EXPERT_XLSX = os.path.join(ROOT, "data", "Cambodia_Medicine_AI_Validation_Questions_EN_KM_v1.xlsx")

LANGS = {"km": ("khm", "Khmer"), "lo": ("lao", "Lao"), "vi": ("vie", "Vietnamese")}   # code: (NLLB/ISO code, name)
ALL_LANGS = ["en", *LANGS]
SEALION = "Gemma-SEA-LION-v4-27B-IT"
BGE_M3, RERANKER, NLLB_MODEL = "BAAI/bge-m3", "BAAI/bge-reranker-v2-m3", "facebook/nllb-200-3.3B"


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def read_jsonl(path):
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()] if os.path.exists(path) else []


def write_jsonl(path, rows, mode="w"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, mode, encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def read_json(path, default=None):
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else default


def write_json(path, obj, indent=1):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(obj, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=indent)


def write_text(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")


def section_of(chunk_id):
    """Chunk ids look like s07_0012: section 7."""
    return int(chunk_id[1:3])


def section_name(citation):
    """'Ch. I §4 Shock, p. 31' -> 'Ch. I §4 Shock'."""
    return re.sub(r",\s*pp?\.\s*\d+.*$", "", citation)


# ---------------------------------------------------------------- SEA-LION (vLLM env)
def _clean(raw):
    """Strip what the model sometimes wraps around a translation (think tags, code fences, <text> tags, a preamble)."""
    t = re.sub(r"<think>.*?</think>", "", raw or "", flags=re.S).strip()
    t = re.sub(r"^```\w*\n|\n```$", "", t).strip()
    t = re.sub(r"^\s*<text>\s*|\s*</text>\s*$", "", t).strip()
    lines = t.split("\n")
    while lines and re.search(r"(translat|here is|here's)[^\n]*:\s*$", lines[0], re.I) and lines[0].isascii():
        lines.pop(0)
    return "\n".join(lines).strip()


class LLM:
    """vLLM with the script mask (script_mask.py) always loaded. `script="km"` on a call keeps the output in Khmer +
    Latin + Greek letters; "vi" means Latin + Greek only."""

    def __init__(self, name=SEALION, max_len=12288, quant=None, gpu_mem=None):
        os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")
        from vllm import LLM as VLLM
        from offline.script_mask import ScriptMask
        kw = {"quantization": quant} if quant else {}           # fp8 = weight-only FP8 on A100: ~2x the KV cache
        if gpu_mem:
            kw["gpu_memory_utilization"] = gpu_mem
        self.llm = VLLM(model=os.path.join(env("models_dir"), name), dtype="bfloat16", max_model_len=max_len,
                        max_num_seqs=256, limit_mm_per_prompt={"image": 0}, enable_prefix_caching=True,
                        logits_processors=[ScriptMask], **kw)
        self.tok = self.llm.get_tokenizer()
        log(f"loaded {name}")

    def prompts(self, system, users):
        return [self.tok.apply_chat_template([{"role": "system", "content": system}, {"role": "user", "content": u}],
                                             tokenize=False, add_generation_prompt=True) for u in users]

    def _params(self, max_tokens, temperature, n, seed, script, **kw):
        from vllm import SamplingParams
        return SamplingParams(temperature=temperature, top_p=0.95 if temperature else 1.0, n=n, seed=seed,
                              max_tokens=max_tokens, extra_args={"script": script} if script else None, **kw)

    def gen(self, prompts, max_tokens, temperature=0.0, n=1, seed=0, script=None):
        """-> per prompt, n (text, cut_off) pairs. max_tokens: one int or one per prompt."""
        mts = max_tokens if isinstance(max_tokens, list) else [max_tokens] * len(prompts)
        outs = self.llm.generate(prompts, [self._params(m, temperature, n, seed, script) for m in mts], use_tqdm=True)
        return [[(_clean(o.text), o.finish_reason == "length") for o in out.outputs] for out in outs]

    def gen_json(self, system, users, schema, max_tokens, temperature=0.0, n=1, seed=0, script=None):
        """Schema-constrained JSON -> per prompt, n parsed dicts (None if cut off or invalid). `system`, `schema` and
        `max_tokens` may each be one value or one per prompt."""
        from vllm.sampling_params import StructuredOutputsParams
        k = len(users)
        each = lambda x: x if isinstance(x, list) else [x] * k
        # no free whitespace between JSON tokens: the model could emit it until the token limit
        sps = [self._params(m, temperature, n, seed, script,
                            structured_outputs=StructuredOutputsParams(json=s, disable_any_whitespace=True))
               for s, m in zip(each(schema), each(max_tokens))]
        ps = [self.prompts(s, [u])[0] for s, u in zip(each(system), users)]
        res = []
        for out in self.llm.generate(ps, sps, use_tqdm=True):
            row = []
            for o in out.outputs:
                try:
                    row.append(json.loads(o.text) if o.finish_reason != "length" else None)
                except json.JSONDecodeError:
                    row.append(None)
            res.append(row)
        return res

    def budget(self, text, factor=8.0, cap=6144):
        """Output token budget for a translation: Khmer/Lao take ~3 Gemma tokens per English token, tables more."""
        return min(cap, max(256, int(factor * len(self.tok(text, add_special_tokens=False)["input_ids"])) + 64))


# ---------------------------------------------------------------- BGE-M3 / reranker / NLLB (sentence-transformers env)
def hub_cache(shared=True):
    return os.path.join(env("hf_shared_cache") if shared else env("hf_home"), "hub")


def device():
    import torch
    return "cuda" if torch.cuda.is_available() else "cpu"


def load_embedder(path=BGE_M3):
    """Base BGE-M3 from the shared cache, or a fine-tuned copy from a local folder."""
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(path, cache_folder=hub_cache(), device=device())


def encode(model, texts, bs=128):
    import numpy as np
    return model.encode(texts, batch_size=bs, normalize_embeddings=True, convert_to_numpy=True,
                        show_progress_bar=False).astype(np.float32)


def load_reranker(max_length=384):
    import torch
    from sentence_transformers import CrossEncoder
    dev = device()
    return CrossEncoder(RERANKER, cache_folder=hub_cache(shared=False), device=dev, max_length=max_length,
                        model_kwargs={"dtype": torch.float16} if dev == "cuda" else {})


def rerank_scores(ce, pairs, bs=256):
    """(query, candidate text) pairs -> sigmoid scores in [0, 1]."""
    import torch
    return ce.predict(pairs, batch_size=bs, activation_fn=torch.nn.Sigmoid(), show_progress_bar=False)


def natural(text, lang):
    """NLLB puts spaces between Khmer / Lao words; people do not type them."""
    return NO_SPACE[lang].sub("", text) if lang in NO_SPACE else text


NO_SPACE = {"km": re.compile(r"(?<=[ក-៿])[  ]+(?=[ក-៿])"),
            "lo": re.compile(r"(?<=[຀-໿])[  ]+(?=[຀-໿])")}


class Nllb:
    """NLLB-200-3.3B, used only to write test queries in a wording the bank's translator (SEA-LION) did not choose."""
    CODES = {"en": "eng_Latn", "km": "khm_Khmr", "lo": "lao_Laoo", "vi": "vie_Latn"}

    def __init__(self):
        import torch
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
        self.tok = AutoTokenizer.from_pretrained(NLLB_MODEL, cache_dir=hub_cache())
        self.model = AutoModelForSeq2SeqLM.from_pretrained(NLLB_MODEL, cache_dir=hub_cache(),
                                                           dtype=torch.float16).to("cuda").eval()

    def __call__(self, texts, src, tgt, bs=64):
        import torch
        self.tok.src_lang = self.CODES[src]
        res = [None] * len(texts)
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
        for s in range(0, len(order), bs):
            idx = order[s:s + bs]
            enc = self.tok([texts[i] for i in idx], return_tensors="pt", padding=True, truncation=True,
                           max_length=256).to("cuda")
            with torch.no_grad():
                g = self.model.generate(**enc, forced_bos_token_id=self.tok.convert_tokens_to_ids(self.CODES[tgt]),
                                        num_beams=4, max_new_tokens=200)
            for i, t in zip(idx, self.tok.batch_decode(g, skip_special_tokens=True)):
                res[i] = t
        return res
