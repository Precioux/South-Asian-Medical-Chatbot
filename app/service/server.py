"""HTTP API + web app. Run:  uvicorn service.server:app --host 0.0.0.0 --port 8000

Endpoints (JSON):
    GET  /api/health                 corpus counts, version, quarantined items
    POST /api/ask      {q, section?}  -> not_covered | pick_section | suggestions
    GET  /api/item/{qa_id}           -> stored answer card (answer, evidence, chunk text, citation, look-alikes)
    GET  /api/section/{n}?q=         -> all passages of a section (+ the best ones for q)
    GET  /api/sections?lang=km       -> the 51 sections, titles in the language
    POST /api/feedback {qa_id?, q?, value, reason?}
    POST /api/chat     {messages: [{role, content}, ...]}  -> server-sent events: sources, delta..., done
                       (or not_covered / refused / llm_unavailable / error)
The web app in web/ is served at /.
"""
import contextlib
import mimetypes
import hashlib
import json
import os
import pickle
import threading
import time
from collections import defaultdict, deque

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.gzip import GZipMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, StreamingResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from . import llm
from . import chat as chat_mod
from .chat import Chat
from .flow import Service

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
mimetypes.add_type("application/manifest+json", ".webmanifest")
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/javascript", ".mjs")
mimetypes.add_type("application/wasm", ".wasm")
mimetypes.add_type("application/octet-stream", ".onnx")
mimetypes.add_type("application/octet-stream", ".bin")
INDEX = os.environ.get("INDEX_PATH", os.path.join(ROOT, "data", "index_en.pkl"))
LOG_DIR = os.environ.get("LOG_DIR", os.path.join(ROOT, "logs"))
LOG_QUERIES = os.environ.get("LOG_QUERIES", "1") == "1"
RATE = int(os.environ.get("RATE_PER_MIN", "120"))   # per address; a clinic behind one router shares it
VERSION = "0.8.4"
PIPELINE = int(os.environ.get("PIPELINE", "2"))

_svc, _chat, _lock = None, None, threading.Lock()


def service():
    global _svc
    with _lock:
        if _svc is None:
            if os.path.exists(INDEX):
                with open(INDEX, "rb") as f:
                    _svc = pickle.load(f)
            else:
                _svc = Service.build()
        return _svc


def lang_chunks(text, lang, k=8):
    """Chunks of the stored questions closest to `text` in its own language (BGE-M3 over the language's bank
    wordings): extra candidates for the chat, so a question the model translates badly still finds its passage."""
    s = service()
    S = offline_search(lang)
    if "model" not in S.modes:
        return []
    _, res = S.search(text, "model", k)
    pos = getattr(s, "_chunk_pos", None)
    if pos is None:
        pos = s._chunk_pos = {c["chunk_id"]: i for i, c in enumerate(s.chunks)}
    return [pos[c] for c in dict.fromkeys(S.bank[j]["chunk_id"] for j, _ in res) if c in pos]


def chat_engine():
    global _chat
    if _chat is None:
        _chat = Chat(service(), version=PIPELINE, rerank_in=float(os.environ.get("RERANK_IN", "0.3")))
        _chat.lang_search = lang_chunks
    return _chat


# ------------------------------------------------------------------ small helpers
_hits = defaultdict(deque)


def limited(request):
    """Sliding-window rate limit per client address (kept in memory only, never logged)."""
    ip = request.headers.get("x-forwarded-for", request.client.host if request.client else "?").split(",")[0]
    now, dq = time.time(), _hits[ip]
    while dq and now - dq[0] > 60:
        dq.popleft()
    if len(dq) >= RATE:
        return True
    dq.append(now)
    return False


def log(kind, rec):
    if not LOG_QUERIES:
        return
    os.makedirs(LOG_DIR, exist_ok=True)
    rec = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "kind": kind, **rec}
    with open(os.path.join(LOG_DIR, "events.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def err(status, msg):
    return JSONResponse({"type": "error", "message": msg}, status_code=status)


async def body(request):
    try:
        b = await request.json()
        return b if isinstance(b, dict) else {}
    except Exception:
        return {}


class NoCacheStatic(StaticFiles):
    """The page's files, sent so that browsers always ask whether they changed (no stale app after an update)."""
    async def get_response(self, path, scope):
        r = await super().get_response(path, scope)
        r.headers["Cache-Control"] = "no-cache"
        return r


# ------------------------------------------------------------------ routes
def offline_model_langs(s):
    from .offline import Store, lang_store_dir
    if s.E.mode != "dense":
        return []
    return ["en"] + [l for l in ("km", "lo", "vi") if Store.exists(lang_store_dir(os.path.join(ROOT, "data"), l))]


def phone_model():
    """The search model the phones can download (scripts/build_phone_model.py), or None."""
    p = os.path.join(ROOT, "web", "models", "manifest.json")
    if not os.path.exists(p):
        return None
    try:
        m = json.load(open(p))
        return {"name": m.get("name"), "v": m.get("v"), "bytes": m.get("bytes")}
    except Exception:
        return None


_PHONE_ENC = None


async def phone_embed(request):
    """The question's vector from the phone's model file, computed here (checks that the phone gives the same)."""
    global _PHONE_ENC
    from . import phone as PH
    if not PH.encoder_available():
        return err(404, "no phone model on this server (PHONE=1 bash run_mac.sh)")
    b = await body(request)
    q = str(b.get("q", ""))[:500]
    if _PHONE_ENC is None:
        _PHONE_ENC = PH.OnnxEncoder()
    v = _PHONE_ENC([q])[0]
    return JSONResponse({"q": q, "vec": [round(float(x), 6) for x in v]})


async def health(request):
    s = service()
    src = os.path.join(ROOT, "data", "corpus", "source.json")
    corpus = json.load(open(src)) if os.path.exists(src) else {}
    return JSONResponse({"ok": True, "version": VERSION, "chat": True, "pipeline": PIPELINE, "corpus": corpus,
                         "language": "en", "search": s.E.mode,
                         "llm": {"model": llm.MODEL, "reachable": llm.available(timeout=2.0),
                                 "max_per_min": llm.MAX_PER_MIN, "pivot": chat_mod.PIVOT,
                                 "thinking_off": llm._opts["no_think"], "probe": llm.probe_result},
                         "chunks": len(s.chunks),
                         "bank_items_served": len(s.E.bank), "quarantined": len(s.quarantine),
                         "sections": len(s.sections),
                         "offline": {"languages": ["en", "km", "lo", "vi"], "default_mode": OFFLINE_MODE,
                                     "model_languages": offline_model_langs(s), "phone_model": phone_model()}})


async def ask(request):
    if limited(request):
        return err(429, "too many requests, try again in a minute")
    b = await body(request)
    q = b.get("q")
    if not isinstance(q, str) or not q.strip():
        return err(400, "missing question")
    if len(q) > 1000:
        return err(400, "question too long")
    sec = b.get("section")
    if sec is not None and not (isinstance(sec, int) or (isinstance(sec, str) and sec.isdigit())):
        return err(400, "bad section")
    out = service().ask(q, section=int(sec) if sec is not None else None)
    if out.get("type") == "error":
        return err(400, out["message"])
    log("ask", {"q": out.get("query"), "section": sec, "result": out["type"],
                "items": [i["qa_id"] for i in out.get("items", [])],
                "sections": [o["section"] for o in out.get("options", [])]})
    out.pop("debug", None)
    return JSONResponse(out)


async def item(request):
    if limited(request):
        return err(429, "too many requests")
    out = service().item(request.path_params["qa_id"], lang=request.query_params.get("lang", "en"))
    if out is None:
        return err(404, "unknown item")
    log("item", {"qa_id": out["qa_id"]})
    return JSONResponse(out)


async def section(request):
    n = request.path_params["n"]
    if not n.isdigit():
        return err(400, "bad section")
    q = request.query_params.get("q")
    out = service().section(int(n), q=q[:300] if q else None, lang=request.query_params.get("lang", "en"))
    if out is None:
        return err(404, "unknown section")
    if q:
        log("section", {"section": int(n), "q": q[:300]})
    return JSONResponse(out)


async def sections(request):
    lang = request.query_params.get("lang", "en")
    return JSONResponse({"sections": service().section_list(lang=lang if lang in ("en", "km", "lo", "vi") else "en")})


# ------------------------------------------------------------------ offline mode (search only, 4 languages)
_off, _off_groups, _off_lock = {}, None, threading.Lock()
OFFLINE_MODE = os.environ.get("OFFLINE_MODE", "model")


def offline_search(lang):
    """The language's offline search over the served bank, built on first use (a few seconds)."""
    from .offline import OfflineSearch, Store, answer_groups, extra_store_dir, lang_store_dir
    global _off_groups
    with _off_lock:
        if lang not in _off:
            s = service()
            if _off_groups is None:
                _off_groups = answer_groups(s.E.bank)
            dense = s.E.dense if s.E.mode == "dense" else None
            store = None
            if dense is not None:
                if lang == "en":
                    store = dense
                else:
                    d = lang_store_dir(os.path.join(ROOT, "data"), lang)
                    store = Store(d) if Store.exists(d) else None
            xd = extra_store_dir(os.path.join(ROOT, "data"), lang)
            extra = Store(xd) if (store is not None and Store.exists(xd)) else None
            _off[lang] = OfflineSearch(s.E.bank, lang, store=store, encode=dense.encode if dense else None,
                                       groups=_off_groups, chunks=s.chunks, extra=extra)
        return _off[lang]


def offline_thresholds():
    p = os.path.join(ROOT, "data", "offline_thresholds.json")
    try:
        return json.load(open(p))
    except (OSError, ValueError):
        return {}


async def offline(request):
    from .offline import LANGS
    if limited(request):
        return err(429, "too many requests, try again in a minute")
    b = await body(request)
    q, lang, mode = b.get("q"), b.get("lang", "en"), b.get("mode") or OFFLINE_MODE
    if not isinstance(q, str) or not q.strip():
        return err(400, "missing question")
    if len(q) > 1000:
        return err(400, "question too long")
    if lang not in LANGS:
        return err(400, "unknown language")
    s, S = service(), offline_search(lang)
    q = " ".join(q.split())[:300]
    # the team's offline flow: 3 sections first, then the closest stored questions inside the picked one
    mode, best, found = S.search_sections(q, mode if isinstance(mode, str) else OFFLINE_MODE)
    th = offline_thresholds().get(lang, {}).get(mode)

    def one(rank, j, score):
        r = S.bank[j]
        c = s.cbyid[r["chunk_id"]]
        sec = s.sections[r["section"]]
        return {"rank": rank, "qa_id": r["qa_id"], "score": round(score, 3),
                "question": r["question"].get(lang) or r["question"]["en"],
                "answer": r["answer"].get(lang) or r["answer"]["en"],
                "section": r["section"], "chapter": sec.get("chapter"),
                "section_title": sec["title"].get(lang) or sec["title"]["en"],
                "citation": (r.get("citation") or {}).get(lang) or c["citation"].get(lang) or c["citation"]["en"],
                "pages": c.get("printed_pages")}
    sections = []
    for n, sc, hits in found:
        sec = s.sections[n]
        sections.append({"section": n, "score": round(sc, 3), "chapter": sec.get("chapter"),
                         "title": sec["title"].get(lang) or sec["title"]["en"],
                         "results": [one(rank, j, score) for rank, (j, score) in enumerate(hits, 1)]})
    log("offline", {"q": q, "lang": lang, "mode": mode, "sections": [x["section"] for x in sections],
                    "items": [[y["qa_id"] for y in x["results"]] for x in sections]})
    return JSONResponse({"type": "offline", "flow": "sections", "lang": lang, "mode": mode, "modes": S.modes,
                         "query": q, "weak": bool(th is not None and best < th), "best": round(best, 3),
                         "extra": S.Av is not None, "sections": sections})


async def feedback(request):
    if limited(request):
        return err(429, "too many requests")
    b = await body(request)
    v = b.get("value")
    if v not in ("helpful", "wrong_number", "not_what_i_asked", "hard_to_understand", "wrong"):
        return err(400, "bad feedback value")
    log("feedback", {"value": v, "qa_id": str(b.get("qa_id", ""))[:120], "q": str(b.get("q", ""))[:300]})
    return JSONResponse({"ok": True})


async def chat(request):
    if limited(request):
        return err(429, "too many requests, try again in a minute")
    b = await body(request)
    msgs = b.get("messages")
    if not isinstance(msgs, list) or not msgs or len(msgs) > 40:
        return err(400, "messages must be a list of 1-40 turns")
    clean = []
    for m in msgs:
        if not isinstance(m, dict) or m.get("role") not in ("user", "assistant") or not isinstance(m.get("content"), str):
            return err(400, "bad message")
        if m["role"] == "user" and len(m["content"]) > 1000:
            return err(400, "message too long")
        clean.append({"role": m["role"], "content": m["content"][:4000]})
    engine = chat_engine()
    version = b.get("pipeline")
    if version not in (None, 1, 2):
        return err(400, "pipeline must be 1 or 2")
    lang = b.get("lang", "en")
    if lang not in ("en", "km", "lo", "vi"):
        return err(400, "unknown language")
    exclude = b.get("exclude_items") or []     # tests only: hide these Q&A items from the search
    if not isinstance(exclude, list) or len(exclude) > 20 or not all(isinstance(x, str) for x in exclude):
        return err(400, "exclude_items must be a list of up to 20 qa_ids")

    def events():
        last = {}
        try:
            for ev in engine.turn(clean, version, exclude, lang):
                if ev["type"] in ("done", "not_covered", "refused", "llm_unavailable"):
                    last = ev
                yield "data: " + json.dumps(ev, ensure_ascii=False) + "\n\n"
        except Exception as e:       # never leave the app hanging on a half-written answer
            yield "data: " + json.dumps({"type": "error", "message": f"server error: {type(e).__name__}"}) + "\n\n"
            last = {"type": "error"}
        log("chat", {"q": clean[-1]["content"][:300], "turn": sum(m["role"] == "user" for m in clean),
                     "result": last.get("type"), "query": last.get("query"),
                     "checks": last.get("checks", {}).get("status"),
                     "flagged": last.get("checks", {}).get("flagged"), "removed": last.get("checks", {}).get("removed"),
                     "pipeline": last.get("pipeline"), "lang": lang})

    return StreamingResponse(events(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


async def eval_results(request):
    """Read-only: the latest evaluation results written by scripts/eval_*.py (for the team's test reports)."""
    out = {}
    for name in sorted(os.listdir(os.path.join(ROOT, "eval"))) if os.path.isdir(os.path.join(ROOT, "eval")) else []:
        if name.endswith(".json"):
            try:
                out[name] = json.load(open(os.path.join(ROOT, "eval", name), encoding="utf-8"))
            except ValueError:
                out[name] = None
    return JSONResponse(out)


routes = [
    Route("/api/chat", chat, methods=["POST"]),
    Route("/api/eval", eval_results),
    Route("/api/health", health),
    Route("/api/phone_embed", phone_embed, methods=["POST"]),
    Route("/api/ask", ask, methods=["POST"]),
    Route("/api/offline", offline, methods=["POST"]),
    Route("/api/item/{qa_id}", item),
    Route("/api/section/{n}", section),
    Route("/api/sections", sections),
    Route("/api/feedback", feedback, methods=["POST"]),
    Mount("/", NoCacheStatic(directory=os.path.join(ROOT, "web"), html=True), name="web"),
]
@contextlib.asynccontextmanager
async def lifespan(app):
    service()          # load the index before the first request
    if llm.is_remote() and llm.KEY:
        def _probe():
            r = llm.probe()
            if r.get("ok"):
                print(f"chat model {llm.MODEL}: answered {r['reply']!r} in {r['seconds']} s "
                      f"(thinking {'off' if r['thinking_off'] else 'not switched off'})", flush=True)
            else:
                print(f"!! chat model {llm.MODEL}: {r.get('error') or 'empty answer'} ({r['seconds']} s)", flush=True)
        threading.Thread(target=_probe, daemon=True).start()
    yield


app = Starlette(routes=routes, middleware=[Middleware(GZipMiddleware, minimum_size=800)], lifespan=lifespan)


def build_index():
    """Build the search index once (about 20 s) and save it, so the server starts in a few seconds."""
    s = Service.build()
    os.makedirs(os.path.dirname(INDEX), exist_ok=True)
    with open(INDEX, "wb") as f:
        pickle.dump(s, f, protocol=pickle.HIGHEST_PROTOCOL)
    with open(os.path.join(os.path.dirname(INDEX), "quarantine_en.jsonl"), "w", encoding="utf-8") as f:
        for r in s.quarantine:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    h = hashlib.sha256(open(INDEX, "rb").read()).hexdigest()[:12]
    print(f"index {INDEX} ({os.path.getsize(INDEX) / 1e6:.0f} MB, sha {h}); search mode {s.E.mode}; "
          f"{len(s.E.bank)} items served, {len(s.quarantine)} quarantined")


if __name__ == "__main__":
    build_index()
