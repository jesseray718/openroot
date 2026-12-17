#!/usr/bin/env bash
set -uo pipefail

# CREW DISPATCH v1 - the foreman. Drains the oldest non-empty queue through
# its specialist seat, one seat warm at a time. Every step receipted.
# Doctrine: gate first, receipts after; FTS-first (TODO in v2: THIN check before model call);
# bounded: DRAIN_LIMIT tasks per run; queue keeps everything.

MODE="${MODE:-dry}"
STATE="$HOME/openroot/state/crew"
ROSTER="$STATE/roster.json"
WA="$STATE/workareas"
LOG="$HOME/openroot/state/heart/WORKLOG.md"
TQ="python3 $HOME/openroot/bin/task_queue_v1.py"
DRAIN_LIMIT="${DRAIN_LIMIT:-2}"
CREW_PORTS="8010 8014 8016"    # verifier (8012) handled as a scoring pass in-flow
UTC(){ date -u +%Y-%m-%dT%H:%M:%SZ; }
mkdir -p "$WA"
say(){ echo "[$(UTC)] $*"; }
receipt(){ say "$*"; echo "- $(UTC) dispatch: $*" >> "$LOG"; }

# ---- guards ----
python3 - "$ROSTER" <<'PYEOF' || { echo "REFUSED: roster pins incomplete - finish crew_fetch first"; exit 1; }
import json, sys
r = json.load(open(sys.argv[1]))
need = {"coder","verifier","synthesizer","analyst"}
assert need <= set(r.get("pins", {})), f"missing pins: {need - set(r.get('pins', {}))}"
PYEOF

port_of(){ python3 -c "
import json,sys
r=json.load(open(__import__('os').path.expanduser('$ROSTER')))
print({v['role']:k for k,v in r['seats'].items()}['$1'])"; }
file_of(){ python3 -c "
import json,os
r=json.load(open(os.path.expanduser('$ROSTER')))
print(r['pins']['$1']['file'])"; }

launch_seat(){ # $1=role
  local ROLE="$1" PORT FILE
  PORT="$(port_of "$ROLE")"; FILE="$(file_of "$ROLE")"
  for P in $CREW_PORTS; do
    [ "$P" = "$PORT" ] && continue
    pkill -f "llama-server.*--port $P" 2>/dev/null && say "[SEQ] unloaded :$P" || true
  done
  nohup llama-server -m "$HOME/models-crew/$FILE" --host 127.0.0.1 --port "$PORT" \
    --ctx-size 8192 --threads 6 > "$HOME/logs/llama$PORT.log" 2>&1 &
  say "[LAUNCH] $ROLE :$PORT warming (max 600s)"
  local i; for i in $(seq 1 60); do
    sleep 10
    curl -s -m 3 "http://127.0.0.1:$PORT/health" 2>/dev/null | grep -q ok || continue
    # identity gate: the running model file must match the roster pin's file
    curl -s -m 3 "http://127.0.0.1:$PORT/props" 2>/dev/null | grep -q "$FILE" \
      && { say "[HEALTHY+IDENTITY-OK] $ROLE :$PORT after $((i*10))s ($FILE)"; return 0; } \
      || { say "[IMPOSTOR] $ROLE :$PORT serves wrong model - killing and relaunching"; pkill -f "llama-server.*--port $PORT"; sleep 3;
           nohup llama-server -m "$HOME/models-crew/$FILE" --host 127.0.0.1 --port "$PORT" \
             --ctx-size 8192 --threads 6 > "$HOME/logs/llama$PORT.log" 2>&1 & }
  done
  return 1
}

unload_all(){
  local P; for P in $CREW_PORTS 8012; do pkill -f "llama-server.*--port $P" 2>/dev/null || true; done
}

ask_seat(){ # $1=port  stdin=prompt  stdout=reply text
  local PORT="$1" BODY R
  # FIXC-PYCLIENT v2 (20261216T202125Z): urllib chat-completions client (curl POSTs vanish here)
  R="$(CREW_PORT="$PORT" CREW_TASK="$(cat)" python3 <<'PYPY'
import json, urllib.request, os
body = json.dumps({
    "messages": [
        {"role": "system", "content": "You are a precise engineering assistant in the OpenRoot system: an offline-first, hash-verified (BLAKE3/sha256) compute crew where every model, file, and receipt is cryptographically pinned. Answer tasks concretely and accurately in this context."},
        {"role": "user", "content": os.environ["CREW_TASK"]}],
    "max_tokens": 1024,
    "temperature": 0.2
}).encode()
req = urllib.request.Request(
    "http://127.0.0.1:" + os.environ["CREW_PORT"] + "/v1/chat/completions",
    data=body, headers={"Content-Type": "application/json"})
try:
    d = json.load(urllib.request.urlopen(req, timeout=600))
    print(d["choices"][0]["message"]["content"].strip())
except Exception:
    print("")
PYPY
)"
  [ -n "$R" ] && echo "$R"
}

# ---- pick the oldest non-empty queue ----
CLASS="$($TQ stats | awk '$2=="QUEUED"{print $1" "$3}' | sort -k2 -rn | head -1 | awk '{print $1}')"
if [ -z "$CLASS" ]; then
  say "no queued tasks; nothing to dispatch"
  exit 0
fi
say "dispatching class=$CLASS (limit $DRAIN_LIMIT)"

if [ "$MODE" != "live" ]; then
  $TQ list --class "$CLASS"
  say "DRY: would launch $CLASS seat and drain $DRAIN_LIMIT tasks"
  exit 0
fi

# ---- live: launch, claim, drain, verify-enqueue, receipt ----
launch_seat "$CLASS" || { receipt "DISPATCH FAIL: $CLASS seat did not become healthy"; unload_all; exit 1; }
PORT="$(port_of "$CLASS")"
WA="$WA/dispatch-$(date -u +%Y%m%dT%H%M%SZ)"; mkdir -p "$WA"
IDS="$($TQ claim --class "$CLASS" --limit "$DRAIN_LIMIT")"
DONE=0; BOUNCED=0
for ID in $IDS; do
  TEXT="$($TQ show --id "$ID" | python3 -c 'import json,sys; print(json.load(sys.stdin)["text"])')"
  ACCEPT="$($TQ show --id "$ID" | python3 -c 'import json,sys; print(json.load(sys.stdin)["accept"])')"
  printf '%s' "$TEXT" | ask_seat "$PORT" > "$WA/${ID//:/_}.out" || true
  REPLY="$(cat "$WA/${ID//:/_}.out" 2>/dev/null)"
  if [ -z "$REPLY" ]; then
    $TQ bounce --id "$ID" --note "empty model reply; see $WA" >/dev/null
    receipt "BOUNCED $ID: empty reply from $CLASS seat"
    BOUNCED=$((BOUNCED+1)); continue
  fi
  # route through the verifier seat for a score, then close or requeue
  launch_seat verifier >/dev/null 2>&1 || { $TQ done --id "$ID" --note "reply saved unverified (verifier seat unavailable): $WA"; receipt "DONE(unverified) $ID"; DONE=$((DONE+1)); continue; }
  VPORT="$(port_of verifier)"
  PROMPT="Score this work product 0-10 against its acceptance criterion. Reply ONLY 'SCORE: <n>' followed by one line of justification.
ACCEPTANCE: $ACCEPT
WORK PRODUCT:
$REPLY"
  VERDICT="$(printf '%s' "$PROMPT" | ask_seat "$VPORT")"
  SCORE="$(echo "$VERDICT" | grep -oE 'SCORE: *[0-9]+' | grep -oE '[0-9]+' | head -1)"
  say "$ID verdict: ${VERDICT:0:120}"
  if [ -n "$SCORE" ] && [ "$SCORE" -ge 6 ]; then
    $TQ done --id "$ID" --note "verified score=$SCORE: $VERDICT" >/dev/null
    receipt "DONE $ID: $CLASS seat, verifier score=$SCORE (basis=measured)"
    DONE=$((DONE+1))
  else
    $TQ bounce --id "$ID" --note "verifier score=${SCORE:-none}: $VERDICT - requeue with failure context in v2" >/dev/null
    receipt "BOUNCED $ID: verifier rejected (score=${SCORE:-none})"
    BOUNCED=$((BOUNCED+1))
  fi
  # back to the work seat for the next task
  launch_seat "$CLASS" >/dev/null 2>&1 || true
done

unload_all
receipt "DISPATCH COMPLETE: class=$CLASS done=$DONE bounced=$BOUNCED artifacts=$WA (basis=measured)"
say "[DONE] done=$DONE bounced=$BOUNCED"
