"""vLLM (model runner V2) logits processor: keep the output in one script.

SEA-LION writes Thai letters into Lao text and stray Telugu/Thai/Tamil into Khmer (20-chunk test: 11/20 Lao chunks,
4/20 Khmer). vLLM's logit_bias is capped at 1024 tokens and ~92k of Gemma's 262k tokens contain other scripts, so this
processor masks them instead. Per request: SamplingParams(extra_args={"script": "km" | "lo" | "vi"}); requests without
it are untouched. Allowed letters: the target script + Latin (drug names, abbreviations) + Greek (μ, β).

Import-light at module level (vLLM also loads the class in the frontend process).
"""
import unicodedata

from vllm.v1.worker.gpu.sample.logits_processor.interface import LogitsProcessor

SCRIPTS = {"km": {"KHMER"}, "lo": {"LAO"}, "vi": set()}
ALWAYS = {"LATIN", "GREEK"}
LANG_IDX = {k: i for i, k in enumerate(SCRIPTS)}


def banned_ids(tokens, lang):
    allowed = SCRIPTS[lang] | ALWAYS
    return [i for i, s in enumerate(tokens)
            if any(ch.isalpha() and unicodedata.name(ch, "UNKNOWN").split()[0] not in allowed for ch in (s or ""))]


class ScriptMask(LogitsProcessor):
    def __init__(self, vllm_config, req_states):
        import numpy as np
        import torch
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(vllm_config.model_config.tokenizer)
        tokens = tok.convert_ids_to_tokens(list(range(len(tok))))
        V = req_states.vocab_size
        # masks[l] = additive mask (0 or -inf) over the model's vocab (may be larger than the tokenizer's)
        self.masks = torch.zeros((len(SCRIPTS), V), dtype=torch.float32, device=req_states.device)
        for lang, l in LANG_IDX.items():
            ids = [i for i in banned_ids(tokens, lang) if i < V]
            self.masks[l, torch.tensor(ids, dtype=torch.long, device=req_states.device)] = float("-inf")
        self.slot_lang = np.full(req_states.max_num_reqs, -1, dtype=np.int64)
        self.slot_lang_dev = torch.full((req_states.max_num_reqs,), -1, dtype=torch.long, device=req_states.device)
        self.dirty = False

    @classmethod
    def validate_params(cls, sampling_params):
        s = (sampling_params.extra_args or {}).get("script")
        if s is not None and s not in SCRIPTS:
            raise ValueError(f"extra_args.script must be one of {list(SCRIPTS)}, got {s!r}")

    def add_request(self, req_idx, sampling_params):
        s = (sampling_params.extra_args or {}).get("script")
        self.slot_lang[req_idx] = LANG_IDX[s] if s else -1
        self.dirty = True
        return s is not None

    def apply_staged_writes(self):
        if self.dirty:
            import torch
            self.slot_lang_dev.copy_(torch.from_numpy(self.slot_lang).to(self.slot_lang_dev.device))
            self.dirty = False

    def apply(self, logits, ctx):
        if not (self.slot_lang[ctx.idx_mapping_np] >= 0).any():
            return logits
        lang = self.slot_lang_dev[ctx.expanded_idx_mapping]            # [rows]
        rows = lang >= 0
        logits[rows] += self.masks[lang[rows]]
        return logits
