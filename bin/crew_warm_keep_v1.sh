#!/usr/bin/env bash
PORT=8010
MODEL=Qwen2.5-Coder-14B-Instruct-Q4_K_M.gguf
if curl -s -m 2 "http://127.0.0.1:$PORT/health" 2>/dev/null | grep -q ok; then
  exit 0
fi
pgrep -f "llama-server.*--port $PORT" >/dev/null || {
  nohup llama-server -m "$HOME/models-crew/$MODEL" --host 127.0.0.1 --port "$PORT" \
    --ctx-size 8192 --threads 6 >> "$HOME/logs/llama$PORT.log" 2>&1 &
  echo "$(date -u +%FT%TZ) warm-keep: relaunched :$PORT"
}
