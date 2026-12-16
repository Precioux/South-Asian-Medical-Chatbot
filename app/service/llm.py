"""Client for any OpenAI-compatible chat server: mlx_lm.server on a Mac, llama.cpp server, vLLM, Ollama, or a cloud
API such as AI Singapore's SEA-LION API. Configured by environment variables:

    LLM_BASE_URL     default http://127.0.0.1:8081/v1   (run_mac.sh starts mlx_lm.server there)
    LLM_MODEL        default mlx-community/Qwen3-4B-Instruct-2507-4bit
    LLM_API_KEY      only for cloud APIs
    LLM_MAX_PER_MIN  requests per minute this server may send (default 10 for api.sea-lion.ai: its trial limit,
                     else no limit). Requests wait for a free slot instead of failing.
    LLM_THINKING     0 (default): ask "thinking" models (Qwen3.5/3.6, SEA-LION v4.5) to answer directly. They think by
                     default, which costs minutes per answer and can use up all the tokens before the answer starts.

SEA-LION API: LLM_BASE_URL=https://api.sea-lion.ai/v1 LLM_MODEL=aisingapore/Qwen-SEA-LION-v4.5-27B-IT LLM_API_KEY=...
"""
import collections
import json
import os
import re
import threading
import time

import requests

BASE = os.environ.get("LLM_BASE_URL", "http://127.0.0.1:8081/v1").rstrip("/")
MODEL = os.environ.get("LLM_MODEL", "mlx-community/Qwen3-4B-Instruct-2507-4bit")
KEY = os.environ.get("LLM_API_KEY", "")
MAX_PER_MIN = int(os.environ.get("LLM_MAX_PER_MIN") or ("10" if "sea-lion.ai" in BASE else "0"))
THINK = re.compile(r"<think>.*?</think>\s*", re.S)   # models that "think" first (Qwen3, SEA-LION v4.5): never shown
RETRY = (429, 500, 502, 503, 504)
NO_THINK = {"chat_template_kwargs": {"enable_thinking": False}}   # vLLM, SGLang and most OpenAI-compatible servers
_opts = {"no_think": os.environ.get("LLM_THINKING", "0") != "1"}
probe_result = {}

_sent = collections.deque()          # times of the requests sent in the last minute
_slot = threading.Lock()
_avail = {"t": 0.0, "ok": False}


class LLMError(Exception):
    pass


def _headers():
    h = {"Content-Type": "application/json"}
    if KEY:
        h["Authorization"] = f"Bearer {KEY}"
    return h


def is_remote():
    return not re.match(r"https?://(127\.0\.0\.1|localhost|llm|0\.0\.0\.0)(:|/|$)", BASE)


def _wait_slot(deadline=120.0):
    """Keep under MAX_PER_MIN requests per minute (shared by every chat on this server)."""
    if not MAX_PER_MIN:
        return
    t0 = time.time()
    while True:
        with _slot:
            now = time.time()
            while _sent and now - _sent[0] > 60:
                _sent.popleft()
            if len(_sent) < MAX_PER_MIN:
                _sent.append(now)
                return
            wait = 60 - (now - _sent[0]) + 0.2
        if time.time() - t0 + wait > deadline:
            raise LLMError("too many requests to the language model right now; try again in a minute")
        time.sleep(min(wait, 5))


def _post(body, stream=False, timeout=60, tries=4):
    """POST /chat/completions with a request slot; retried on 429 and 5xx (not after streaming began)."""
    last = None
    for k in range(tries):
        _wait_slot()
        sent = {**body, **NO_THINK} if _opts["no_think"] else body
        try:
            r = requests.post(BASE + "/chat/completions", headers=_headers(), json=sent, stream=stream,
                              timeout=(5, timeout) if stream else timeout)
        except requests.RequestException as e:
            last = e
            time.sleep(2 * (k + 1))
            continue
        if r.status_code in (400, 422) and _opts["no_think"] and "chat_template_kwargs" in (r.text or "")[:2000]:
            _opts["no_think"] = False      # this server does not take the switch: send requests without it
            print("model server refused the thinking switch (chat_template_kwargs): sending requests without it")
            continue
        if r.status_code in RETRY and k < tries - 1:
            ra = r.headers.get("Retry-After")
            time.sleep(min(float(ra), 30) if ra and ra.replace(".", "", 1).isdigit() else 6 * (k + 1))
            last = LLMError(f"HTTP {r.status_code}")
            continue
        try:
            r.raise_for_status()
        except requests.RequestException as e:
            raise LLMError(str(e)) from e
        return r
    raise LLMError(str(last))


def available(timeout=2.0, max_age=None):
    """Is the model server reachable? Cached (2 min for a cloud API, so the app's health checks do not use up its
    request limit; 10 s for a local server)."""
    max_age = (120 if is_remote() else 10) if max_age is None else max_age
    if time.time() - _avail["t"] < max_age:
        return _avail["ok"]
    try:
        r = requests.get(BASE + "/models", headers=_headers(), timeout=timeout)
        ok = r.ok
    except requests.RequestException:
        ok = False
    _avail.update(t=time.time(), ok=ok)
    return ok


def complete(messages, max_tokens=80, temperature=0.0, timeout=60):
    """One non-streamed answer (rewrites follow-ups, translates questions and answers)."""
    r = _post({"model": MODEL, "messages": messages, "max_tokens": max_tokens, "temperature": temperature,
               "stream": False}, timeout=timeout)
    try:
        ch = r.json()["choices"][0]
        out = THINK.sub("", ch["message"].get("content") or "").strip()
    except (KeyError, IndexError, ValueError, AttributeError) as e:
        raise LLMError(str(e)) from e
    if not out and _thought(ch.get("message") or {}, ch.get("message", {}).get("content") or ""):
        raise LLMError("the model spent all its tokens thinking and wrote no answer")
    return out


def _thought(part, text=""):
    """Did the model think (a separate reasoning field, or an unfinished <think> block)?"""
    return bool(part.get("reasoning_content") or part.get("reasoning") or "<think>" in text)


def stream(messages, max_tokens=700, temperature=0.1, timeout=180):
    """Yield text pieces as the model writes them (server-sent events)."""
    r = _post({"model": MODEL, "messages": messages, "max_tokens": max_tokens, "temperature": temperature,
               "stream": True}, stream=True, timeout=timeout)
    r.encoding = "utf-8"
    head, thinking = "", None          # None: not known yet; True: inside <think>; False: normal text
    shown, thought, finish = 0, False, None
    try:
        for line in r.iter_lines(decode_unicode=True):
            if not line or not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                ch = json.loads(data)["choices"][0]
            except (ValueError, KeyError, IndexError):
                continue
            part = ch.get("delta") or ch.get("message") or {}
            thought = thought or _thought(part)
            piece = part.get("content") or ""
            if piece and thinking is not False:
                head += piece
                if thinking is None:
                    if head.lstrip().startswith("<think>"):
                        thinking = True
                    elif len(head.lstrip()) >= 7 or not "<think>".startswith(head.lstrip()):
                        thinking, piece = False, head
                    else:
                        piece = ""
                if thinking:
                    piece = ""
                    if "</think>" in head:
                        thinking, piece = False, head.split("</think>", 1)[1].lstrip()
            if piece:
                shown += len(piece)
                yield piece
            if ch.get("finish_reason"):
                finish = ch["finish_reason"]
                break
    except requests.RequestException as e:
        raise LLMError(str(e)) from e
    if thinking is None and head.strip():    # a very short answer that began like "<think>" ("<", "<t")
        shown += len(head)
        yield head
    if not shown and (thought or thinking):
        raise LLMError("the model spent all its tokens thinking and wrote no answer"
                       + (" (stopped at the token limit)" if finish == "length" else ""))


def probe():
    """One short request at start-up: is the model answering, how fast, and without thinking?"""
    t0 = time.time()
    try:
        out = complete([{"role": "user", "content": "Reply with the single word OK."}], max_tokens=20, timeout=90)
        probe_result.update(ok=bool(out), reply=out[:40], seconds=round(time.time() - t0, 1),
                            thinking_off=_opts["no_think"])
    except LLMError as e:
        probe_result.update(ok=False, error=str(e)[:200], seconds=round(time.time() - t0, 1),
                            thinking_off=_opts["no_think"])
    return probe_result
