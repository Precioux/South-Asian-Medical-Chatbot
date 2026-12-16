"""Stand-in for an OpenAI-compatible model server, for tests only:  python scripts/fake_llm.py 8099
Streams an answer built from the SOURCES it receives (first sentence of [1] and [2], tagged), plus one claim with
an invented dose, so the checks have something to catch. Rewrite requests (non-streamed) echo the last message."""
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import uvicorn
from starlette.applications import Starlette
from starlette.responses import JSONResponse, StreamingResponse
from starlette.routing import Route


async def models(request):
    return JSONResponse({"data": [{"id": "fake"}]})


def answer_from(prompt):
    srcs = re.findall(r"\[(\d)\] [^\n]+\n([^\n]+)", prompt)
    lines = ["The guideline gives these steps:"]
    for n, txt in srcs[:2]:
        sent = re.split(r"(?<=[.!?])\s", re.sub(r"^[-*#|\s]+", "", txt).strip())[0][:200].rstrip(".")
        lines.append(f"{len(lines)}. {sent} [{n}].")
    lines.append(f"{len(lines)}. Give furosemide 40 mg IV [1].")
    lines.append("What is the blood potassium level?")
    return "\n".join(lines)


FILL = {"Khmer": "ការ", "Lao": "ການ", "Vietnamese": "việc"}
NEG = {"Khmer": "មិន", "Lao": "ບໍ່", "Vietnamese": "không"}
KEEP = re.compile(r"^(?:mg|mcg|ml|mL|L|kg|g|mmHg|mmol|IV|IM|SpO2|GCS|CT|NEWS-2|min|h)$")
CALLS = {"translate_q": 0, "translate_a": 0, "retry": 0}


def fake_translate(line, lang):
    """A stand-in 'translation' that keeps what the checks look at: numbers, tags, units, drug names, comparisons
    (as symbols) and negation; every other word becomes a word of the target script."""
    t = re.sub(r"(?i)\b(?:at least|no less than)\s+(\d)", r"≥ \1", line)
    t = re.sub(r"(?i)\b(?:less than|below)\s+(\d)", r"< \1", t)
    t = re.sub(r"(?i)\b(?:more than|greater than|above)\s+(\d)", r"> \1", t)
    t = re.sub(r"(?i)(\d+(?:\.\d+)?)\s*(\S*)\s+or more\b", r"≥ \1 \2", t)
    neg = bool(re.search(r"(?i)\b(not|never|avoid\w*)\b|n't", t))
    from service.mt_checks import DRUG_RE
    def word(m):
        w = m.group(0)
        return w if DRUG_RE.fullmatch(w) or KEEP.match(w) else FILL[lang]
    t = re.sub(r"(?<![\w\[])[A-Za-z][A-Za-z'-]*", word, t)
    return (NEG[lang] + " " + t) if neg else t


async def chat(request):
    b = await request.json()
    msgs = b["messages"]
    system = msgs[0]["content"] if msgs and msgs[0]["role"] == "system" else ""
    if not b.get("stream") and system.startswith("You translate a health worker's question"):
        CALLS["translate_q"] += 1
        return JSONResponse({"choices": [{"message": {"role": "assistant", "content": msgs[-1]["content"]}}]})
    if not b.get("stream") and system.startswith("You translate a clinical answer"):
        lang = re.search(r"from English into (\w+)", system).group(1)
        retry = "An earlier translation" in system
        CALLS["retry" if retry else "translate_a"] += 1
        out = []
        for line in msgs[-1]["content"].splitlines():
            m = re.match(r"^L(\d+): (.*)$", line)
            if not m:
                continue
            tr = fake_translate(m.group(2), lang)
            if "TESTFAIL" in m.group(2) and not retry:       # first try loses the numbers: must be retried
                tr = re.sub(r"\d+", "", tr)
            if "ALWAYSFAIL" in m.group(2):                    # never right: must fall back to English
                tr = re.sub(r"\d+", "", tr)
            out.append(f"L{m.group(1)}: {tr}")
        return JSONResponse({"choices": [{"message": {"role": "assistant", "content": "\n".join(out)}}]})
    if not b.get("stream"):
        last = msgs[-1]["content"].split("USER (last message):")[-1].strip()
        return JSONResponse({"choices": [{"message": {"role": "assistant", "content": last}}]})
    text = answer_from(msgs[-1]["content"])

    def gen():
        for tok in re.findall(r"\S+\s*", text):
            yield "data: " + json.dumps({"choices": [{"delta": {"content": tok}, "finish_reason": None}]}) + "\n\n"
            time.sleep(0.01)
        yield "data: " + json.dumps({"choices": [{"delta": {}, "finish_reason": "stop"}]}) + "\n\n"
        yield "data: [DONE]\n\n"
    return StreamingResponse(gen(), media_type="text/event-stream")


app = Starlette(routes=[Route("/v1/models", models), Route("/v1/chat/completions", chat, methods=["POST"])])
if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[1]) if len(sys.argv) > 1 else 8099, log_level="warning")
