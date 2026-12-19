#!/usr/bin/env bash
set -uo pipefail
MODE="${MODE:-dry}"
export PATH="$HOME/.local/bin:$PATH"
DEST="$HOME/models-crew"
mkdir -p "$DEST"

# role|candidates(each repo:filename)|approx_GB
MODELS=(
  "coder|bartowski/Qwen2.5-Coder-14B-Instruct-GGUF:Qwen2.5-Coder-14B-Instruct-Q4_K_M.gguf|9.0"
  "verifier|mradermacher/Skywork-Reward-V2-Llama-3.1-8B-GGUF:Skywork-Reward-V2-Llama-3.1-8B.Q4_K_M.gguf QuantFactory/Skywork-Critic-Llama-3.1-8B-GGUF:Skywork-Critic-Llama-3.1-8B.Q4_K_M.gguf|5.5"
  "synthesizer|ggml-org/Qwen3-14B-GGUF:Qwen3-14B-Q4_K_M.gguf|9.3"
  "analyst|bartowski/openai_gpt-oss-20b-GGUF:openai_gpt-oss-20b-Q4_K_M.gguf ggml-org/gpt-oss-20b-GGUF:gpt-oss-20b-MXFP4.gguf|11.7"
)

fetch_one(){ # $1=role $2=candidates(space-sep, each repo:filename)
  local ROLE="$1" CAND REPO FILE
  for CAND in $2; do
    REPO="${CAND%%:*}"; FILE="${CAND##*:}"
    if [ -f "$DEST/$FILE" ]; then
      echo "[HAVE] $ROLE: $FILE already present"
      return 0
    fi
    echo "[TRY] $ROLE <- $REPO/$FILE"
    if "$HOME/.local/bin/hf" download "$REPO" "$FILE" --local-dir "$DEST" >/dev/null 2>&1; then
      echo "[OK] $ROLE: $FILE from $REPO ($(du -h "$DEST/$FILE" | cut -f1))"
      return 0
    fi
  done
  echo "[MISS] $ROLE: no candidate repo served its file"
  return 1
}

FAILS=0
while IFS='|' read -r ROLE CANDS GB; do
  if [ "$MODE" = dry ]; then
    echo "[PLAN] $ROLE (~${GB}GB) from: $CANDS"
  else
    fetch_one "$ROLE" "$CANDS" || FAILS=$((FAILS+1))
  fi
done < <(printf '%s\n' "${MODELS[@]}")

if [ "$MODE" = dry ]; then
  echo "DRY COMPLETE. Disk: $(df -h / | tail -1)"
  exit 0
fi

# ---- WRITE ROSTER PINS (verifier accepts EITHER of its two files) ----
python3 - "$DEST" <<'PYEOF'
import hashlib, json, os, sys
DEST = sys.argv[1]
def pin(fn):
    p = os.path.join(DEST, fn)
    if not os.path.exists(p): return None
    return {"file": fn, "sha256": hashlib.sha256(open(p,'rb').read()).hexdigest(),
            "bytes": os.path.getsize(p)}

pins = {}
for role, fn in [("coder","Qwen2.5-Coder-14B-Instruct-Q4_K_M.gguf"),
                 ("synthesizer","Qwen3-14B-Q4_K_M.gguf"),
                 ("analyst","openai_gpt-oss-20b-Q4_K_M.gguf"),
                 ("analyst","gpt-oss-20b-MXFP4.gguf")]:
    d = pin(fn)
    if d:
        pins[role] = d
        print(f"[PIN] {role}: sha256={d['sha256'][:16]}... ({fn})")
v = pin("Skywork-Reward-V2-Llama-3.1-8B.Q4_K_M.gguf") or pin("Skywork-Critic-Llama-3.1-8B.Q4_K_M.gguf")
if v:
    pins["verifier"] = v
    print(f"[PIN] verifier: sha256={v['sha256'][:16]}... ({v['file']})")
roster = {"comment":"crew v1 - hash pins authoritative, filenames cosmetic",
          "seats": {"8010":{"role":"coder"}, "8012":{"role":"verifier"},
                    "8014":{"role":"synthesizer"}, "8016":{"role":"analyst"}},
          "pins": pins}
with open(os.path.expanduser("~/openroot/state/crew/roster.json"),"w") as f:
    json.dump(roster, f, indent=1)
print("[ROSTER] pins=%d/4 written" % len(pins))
PYEOF
echo "[FETCH DONE] fails=$FAILS  disk: $(df -h / | tail -1)"
[ "$FAILS" -eq 0 ] || exit 1
