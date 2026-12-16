#!/bin/bash
# Frontline Guide online service: set up and run on a Mac (also works on Linux).
#   bash run_mac.sh            install, compute vectors, build the index, start the server
#   TUNNEL=1 bash run_mac.sh   also an https address for testing the installable app on a phone (needs cloudflared:
#                              brew install cloudflared). Phones only keep the app offline over https.
#   OFFLINE=1 bash run_mac.sh  offline mode in Khmer, Lao and Vietnamese: compute their search vectors once (20-40 min)
#   PHONE=1 bash run_mac.sh    the search model for the phone app: downloads compressed BGE-M3 (0.6 GB, once) and
#                              adds the bank's vectors to the phone packs. Phones then download the model in
#                              Settings (needs https: add TUNNEL=1).
#   SEALION=1 bash run_mac.sh  the chat uses AI Singapore's SEA-LION API (best for Khmer, Lao, Vietnamese) instead of
#                              the small model on this Mac. Asks for your API key (playground.sea-lion.ai -> API Key
#                              Manager -> Create New Trial API Key); the key is typed here, never shown or logged.
#   LEXICAL=1 bash run_mac.sh  skip the neural models (step 1 search only)
#   LLM_MODEL=... bash run_mac.sh   another chat model (default mlx-community/Qwen3-4B-Instruct-2507-4bit)
#   LLM_BASE_URL=... LLM_API_KEY=... bash run_mac.sh   use a model server elsewhere instead of the local one
set -euo pipefail
cd "$(dirname "$0")"
say() { printf '\n== %s\n' "$*"; }
PORT="${PORT:-8000}"
LLM_PORT="${LLM_PORT:-8081}"

# An older Frontline server still running keeps the port, and the browser keeps showing the old app.
free_port() {
  local port=$1 pid cmd
  command -v lsof >/dev/null 2>&1 || return 0
  for pid in $(lsof -ti "tcp:$port" -sTCP:LISTEN 2>/dev/null || true); do
    cmd=$(ps -p "$pid" -o command= 2>/dev/null || true)
    case "$cmd" in
      *service.server*|*mlx_lm.server*|*mlx_lm*server*)
        echo "stopping an older Frontline server on port $port (process $pid)"
        kill "$pid" 2>/dev/null || true; sleep 2 ;;
      *)
        echo "!! Port $port is used by another program: $cmd"
        echo "   Close it, or start on another port: PORT=8010 bash run_mac.sh"
        exit 1 ;;
    esac
  done
}
if [ "${SEALION:-0}" = "1" ]; then
  say "Chat model: SEA-LION API (AI Singapore)"
  export LLM_BASE_URL="https://api.sea-lion.ai/v1"
  export LLM_MODEL="${SEALION_MODEL:-aisingapore/Qwen-SEA-LION-v4.5-27B-IT}"
  if [ -z "${LLM_API_KEY:-}" ] && [ -f "$HOME/.sealion_key" ]; then LLM_API_KEY="$(cat "$HOME/.sealion_key")"; echo "using the key saved in ~/.sealion_key"; fi
  if [ -z "${LLM_API_KEY:-}" ]; then
    printf "Paste your SEA-LION API key (it is not shown), then press Enter: "
    read -rs LLM_API_KEY; echo
    printf "Keep it on this Mac for next time (in ~/.sealion_key, readable only by you)? [y/N] "
    read -r keep
    if [ "$keep" = "y" ] || [ "$keep" = "Y" ]; then (umask 077; printf '%s' "$LLM_API_KEY" > "$HOME/.sealion_key"); fi
  fi
  export LLM_API_KEY
  code=$(curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $LLM_API_KEY" "$LLM_BASE_URL/models" || true)
  case "$code" in
    200) echo "SEA-LION API: key accepted, model $LLM_MODEL (a trial key allows 10 requests a minute)";;
    401|403) echo "!! SEA-LION API refused the key ($code). Run again and paste the key again (or delete ~/.sealion_key).";;
    000) echo "!! SEA-LION API not reachable: check the internet connection. The chat answers once it is reachable.";;
    *) echo "SEA-LION API answered $code to the key check; carrying on (the app shows whether the chat works).";;
  esac
fi

say "0/4 Free the ports"
free_port "$PORT"
if [ -z "${LLM_BASE_URL:-}" ]; then free_port "$LLM_PORT"; fi
echo "ok"

say "1/4 Python environment (Frontline Guide 0.8: SEA-LION chat in 4 languages, search model on the phone)"
PY=""
for c in python3.13 python3.12 python3.11 python3 /opt/homebrew/bin/python3 /usr/local/bin/python3 \
         "$HOME/anaconda3/bin/python3" "$HOME/miniconda3/bin/python3" "$HOME/miniforge3/bin/python3"; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then PY="$c"; break; fi
done
if [ -z "$PY" ]; then echo "Python 3.10 or newer is needed (python.org, Homebrew or Anaconda)."; exit 1; fi
echo "using $($PY --version) at $(command -v $PY)"
[ -d .venv ] || "$PY" -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install -q --upgrade pip
python -m pip install -q -r requirements.txt
if [ "${LEXICAL:-0}" != "1" ]; then python -m pip install -q -r requirements-neural.txt; fi
LOCAL_LLM=0
if [ -z "${LLM_BASE_URL:-}" ] && [ "$(uname -s)" = "Darwin" ] && [ "$(uname -m)" = "arm64" ]; then
  python -m pip install -q "mlx-lm>=0.26"
  LOCAL_LLM=1
fi
export LLM_MODEL="${LLM_MODEL:-mlx-community/Qwen3-4B-Instruct-2507-4bit}"

if [ "${LEXICAL:-0}" != "1" ]; then
  say "2/4 Neural search vectors (first run downloads BGE-M3, about 2.3 GB)"
  # reuse the vectors of an earlier copy of this folder next to this one (saves 10-30 min)
  STORE=data/dense/BAAI__bge-m3
  if [ ! -f "$STORE/vectors.npy" ]; then
    for other in ../frontline-guide*/"$STORE" ../frontline-online*/"$STORE" ../frontline-chat*/"$STORE"; do
      if [ -f "$other/vectors.npy" ] && [ -f "$other/texts.json" ] && [ "$(cd "$other" && pwd)" != "$(pwd)/$STORE" ]; then
        echo "reusing vectors from $other"
        mkdir -p "$STORE"; cp "$other/vectors.npy" "$other/texts.json" "$STORE/"
        break
      fi
    done
    [ -f "$STORE/vectors.npy" ] || echo "(no earlier vectors found next to this folder: computing them, about 5 min)"
  fi
  for lang in km lo vi; do              # Khmer, Lao, Vietnamese vectors of the offline search, from any earlier copy
    if [ ! -f "$STORE/lang_$lang/vectors.npy" ]; then
      for other in ../frontline-guide*/"$STORE" ../frontline-online*/"$STORE"; do
        l="$other/lang_$lang"
        if [ -f "$l/vectors.npy" ] && [ -f "$l/texts.json" ] && [ "$(cd "$other" && pwd)" != "$(pwd)/$STORE" ]; then
          echo "reusing $lang vectors from $other"
          mkdir -p "$STORE/lang_$lang"; cp "$l/vectors.npy" "$l/texts.json" "$STORE/lang_$lang/"; break
        fi
      done
    fi
  done
  for other in ../frontline-guide*/data/offline_thresholds.json; do      # thresholds of an earlier phone test
    if [ -f "$other" ] && [ "$(cd "$(dirname "$other")" && pwd)" != "$(pwd)/data" ] && grep -q '"phone"' "$other" && ! grep -q '"phone"' data/offline_thresholds.json 2>/dev/null; then
      echo "reusing the phone test thresholds from $other"; cp "$other" data/offline_thresholds.json; break
    fi
  done
  if [ ! -f data/phone_model/bge-m3/onnx/model_quantized.onnx ]; then   # the phone model, from an earlier copy
    for other in ../frontline-guide*/data/phone_model ../frontline-online*/data/phone_model; do
      if [ -f "$other/bge-m3/onnx/model_quantized.onnx" ] && [ "$(cd "$other" && pwd)" != "$(pwd)/data/phone_model" ]; then
        echo "reusing the phone model from $other"; mkdir -p data; cp -R "$other" data/; break
      fi
    done
  fi
  python scripts/embed_index.py
else
  say "2/4 Skipped (LEXICAL=1)"
fi

say "3/4 Search index and the offline packs for phones"
python -m service.server
if [ "${LEXICAL:-0}" != "1" ]; then     # answers + passages for the offline section flow (first time about 5-10 min)
  python scripts/embed_offline.py --extra --langs en,km,lo,vi || echo "!! answer/passage vectors failed (sections come from the stored questions only)"
fi
python scripts/build_offline_pack.py

if [ "${PHONE:-0}" != "0" ] && [ "${LEXICAL:-0}" != "1" ]; then
  say "Search model for the phone app: compressed BGE-M3 (first time downloads about 0.6 GB)"
  python -m pip install -q -r requirements-phone.txt
  python scripts/embed_offline.py --langs km,lo,vi --serve || echo "!! Khmer/Lao/Vietnamese vectors failed (those packs stay letters-only)"
  if python scripts/build_phone_model.py --check 0; then
    python scripts/build_offline_pack.py
  else
    echo "!! the phone model could not be prepared: phones keep the letters-only offline search"
  fi
fi

if [ "${OFFLINE:-0}" != "0" ] && [ "${LEXICAL:-0}" != "1" ]; then
  say "Offline mode: search vectors for Khmer, Lao and Vietnamese (first time 20-40 min; saved, so a stop is not lost)"
  python scripts/embed_offline.py --langs km,lo,vi || echo "!! offline vectors failed (letters-only search still works)"
fi
if [ "$LOCAL_LLM" = "1" ]; then
  say "Chat model: $LLM_MODEL (first run downloads about 2.3 GB)"
  export LLM_BASE_URL="http://127.0.0.1:$LLM_PORT/v1"
  mkdir -p logs
  python -m mlx_lm.server --model "$LLM_MODEL" --host 127.0.0.1 --port "$LLM_PORT" > logs/llm.log 2>&1 &
  LLM_PID=$!
  trap 'kill $LLM_PID 2>/dev/null' EXIT INT TERM
  for i in $(seq 1 900); do
    code=$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:$LLM_PORT/v1/models || true)
    if [ "$code" != "000" ]; then echo "chat model server is up"; break; fi
    if ! kill -0 $LLM_PID 2>/dev/null; then echo "!! the chat model server stopped: see logs/llm.log"; break; fi
    if [ $((i % 15)) -eq 0 ]; then echo "  still loading the chat model ($i s)..."; fi
    sleep 1
  done
  # warm up: the first answer loads the weights into memory
  echo "loading the chat model into memory (first time: downloads about 2.3 GB, progress in logs/llm.log)..."
  curl -s -o /dev/null http://127.0.0.1:$LLM_PORT/v1/chat/completions -H 'Content-Type: application/json' \
    -d "{\"model\": \"$LLM_MODEL\", \"messages\": [{\"role\": \"user\", \"content\": \"Hi\"}], \"max_tokens\": 4}" || true
fi

if [ "${TUNNEL:-0}" = "1" ]; then
  if command -v cloudflared >/dev/null 2>&1; then
    say "HTTPS address for phones (cloudflared quick tunnel)"
    mkdir -p logs
    cloudflared tunnel --url "http://localhost:$PORT" > logs/tunnel.log 2>&1 &
    TUNNEL_PID=$!
    trap 'kill $TUNNEL_PID ${LLM_PID:-} 2>/dev/null' EXIT INT TERM
    for i in $(seq 1 30); do
      URL=$(grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' logs/tunnel.log | head -1 || true)
      [ -n "$URL" ] && break; sleep 1
    done
    echo "On the phone, open: ${URL:-(see logs/tunnel.log)}   then Install app / Add to Home Screen"
  else
    echo "!! TUNNEL=1 needs cloudflared: brew install cloudflared"
  fi
fi

say "4/4 Server"
IP=""
if command -v ipconfig >/dev/null 2>&1; then IP=$(ipconfig getifaddr en0 2>/dev/null || true); fi
echo "Open http://localhost:$PORT on this computer${IP:+, or http://$IP:$PORT on a phone on the same Wi-Fi}."
echo "The page should greet you with a chat box. If it still shows the old search page, reload it with Cmd+Shift+R."
echo "Stop with Ctrl+C."
if command -v open >/dev/null 2>&1; then (sleep 6; open "http://localhost:$PORT") & fi
uvicorn service.server:app --host 0.0.0.0 --port "$PORT"
