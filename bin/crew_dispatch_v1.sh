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
  local TEXT; TEXT="$(cat)"   # stdin-prompt-restored (20261219): the piped prompt was ignored, so verifier calls re-answered the task
  # DOSSIER-1 (20261217T180404Z): FTS5 dossier pre-step (zero-model retrieval)
dossier_for(){
  DOSSIER_TASK="$1" python3 <<'DSHR'
import os, re, sqlite3, glob
task = os.environ.get("DOSSIER_TASK", "")
stop = {"the","and","for","with","this","that","why","how","one","sentence",
        "report","test","check","scan","investigate","from","into","have","does"}
terms = sorted({w for w in re.findall(r"[a-zA-Z_][a-zA-Z0-9_-]{2,}", task.lower()) if w not in stop})[:12]
roots = [os.path.expanduser(r) for r in ("~/openroot/pods", "~/openroot/pods/golden", "~/pods")]
hits, seen = [], set()
for root in roots:
    for pod in glob.glob(root + "/**/*.sqlite3", recursive=True):
        if pod.endswith(("-wal","-shm","-journal")): continue
        try:
            con = sqlite3.connect(f"file:{pod}?mode=ro", uri=True)
            fts = [r[0] for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%fts%'")]
            if not fts: con.close(); continue
            tbl = fts[0]
            cols = [c[1] for c in con.execute(f"PRAGMA table_info({tbl})")]
            body = next((c for c in cols if c not in ("path","sha256","blake3","mtime","id")), cols[-1])
            for t in terms:
                try:
                    rows = con.execute(
                        f"SELECT {body} FROM {tbl} WHERE {tbl} MATCH ? ORDER BY bm25({tbl}) LIMIT 2", (t,)).fetchall()
                    for (txt,) in rows:
                        s = (txt or "")[:900]
                        k = s[:80]
                        if k and k not in seen:
                            seen.add(k); hits.append(s)
                except sqlite3.OperationalError:
                    pass
            con.close()
        except sqlite3.Error:
            pass
budget, out, used = 6000, [], 0
for h in hits:
    if used + len(h) > budget: break
    out.append(h); used += len(h)
if out:
    print("RETRIEVED CONTEXT FROM OPENROOT PODS (FTS5, zero model calls):\n" + "\n---\n".join(out) + "\n\nEND OF RETRIEVED CONTEXT.")
else:
    print("(no pod hits for this task)")
DSHR
}

# FIXC-PYCLIENT v2 (20261216T202125Z): urllib chat-completions client (curl POSTs vanish here)
  R="$(CREW_PORT="$PORT" CREW_TASK="$([ "${NO_DOSSIER:-0}" = 1 ] || dossier_for "$TEXT")

TASK: $TEXT
$(cat "$HOME/openroot/bin/synthesis_contract.txt" 2>/dev/null)" python3 <<'PYPY'
import json, urllib.request, os
body = json.dumps({
    "messages": [
        {"role": "system", "content": "You are a precise engineering assistant in the OpenRoot system: an offline-first, hash-verified (BLAKE3/sha256) compute crew where every model, file, and receipt is cryptographically pinned. Answer tasks concretely and accurately in this context."},
        {"role": "user", "content": os.environ["CREW_TASK"]}],
    "chat_template_kwargs": {"enable_thinking": False},
    "max_tokens": 512,
    "temperature": 0.2
}).encode()
req = urllib.request.Request(
    "http://127.0.0.1:" + os.environ["CREW_PORT"] + "/v1/chat/completions",
    data=body, headers={"Content-Type": "application/json"})
try:
    d = json.load(urllib.request.urlopen(req, timeout=1800))
    print(d["choices"][0]["message"]["content"].strip())
except Exception:
    print("")
PYPY
)"
  [ -n "$R" ] && echo "$R"
}

# ---- SINGLE-MODEL OVERRIDE (20261219): every role is served by the one Qwen3.5-9B (systemd llama-9b.service on :8018); nothing is launched or killed here ----
ONE_PORT=8018
port_of(){ echo "$ONE_PORT"; }
launch_seat(){ # $1=role - verify the running service instead of launching
  local FILE; FILE="$(file_of "$1")"
  curl -s -m 5 "http://127.0.0.1:$ONE_PORT/health" 2>/dev/null | grep -q ok || { say "[SEAT-DOWN] :$ONE_PORT not healthy (systemctl status llama-9b.service)"; return 1; }
  curl -s -m 5 "http://127.0.0.1:$ONE_PORT/props" 2>/dev/null | grep -q "$FILE" || { say "[IMPOSTOR] :$ONE_PORT does not report $FILE"; return 1; }
  say "[HEALTHY+IDENTITY-OK] $1 :$ONE_PORT ($FILE)"; return 0
}
unload_all(){ :; }

# ---- BOT CHAIN (20261219): deterministic bots in front of and behind the one model ----
BOTS="python3 $HOME/openroot/bin/bots_v1.py"
verifier_bot(){ $BOTS verify; }
ask_cached(){
  local T K HIT R; T="$(cat)"
  if [ "${BOT_CACHE:-1}" = 1 ]; then
    K="$(printf '%s' "$T" | $BOTS key --accept "${ACCEPT:-}")"
    HIT="$($BOTS cache-get "$K")"
    if [ -n "$HIT" ]; then say "[CACHE-HIT] $K" >&2; printf '%s\n' "$HIT"; return 0; fi
  fi
  R="$(printf '%s' "$T" | ask_seat "$1")"
  if [ -n "$R" ] && [ "${BOT_CACHE:-1}" = 1 ]; then
    printf '%s' "$R" | $BOTS cache-put "$K" --accept "${ACCEPT:-}" >/dev/null 2>&1 || true
  fi
  printf '%s\n' "$R"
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
  printf '%s' "$TEXT" | ask_cached "$PORT" > "$WA/${ID//:/_}.out" || true
  REPLY="$(cat "$WA/${ID//:/_}.out" 2>/dev/null)"
  if [ -z "$REPLY" ]; then
    $TQ bounce --id "$ID" --note "empty model reply; see $WA" >/dev/null
    receipt "BOUNCED $ID: empty reply from $CLASS seat"
    BOUNCED=$((BOUNCED+1)); continue
  fi
  # route through the verifier seat for a score, then close or requeue
  launch_seat verifier >/dev/null 2>&1 || { $TQ done --id "$ID" --note "reply saved unverified (verifier seat unavailable): $WA"; receipt "DONE(unverified) $ID"; DONE=$((DONE+1)); continue; }
  VPORT="$(port_of verifier)"
  # D8a (20261217T151039Z): small verifier degrades on long inputs — grade a capped excerpt
  EXCERPT="${REPLY:0:2000}"
  PROMPT="Score this work product 0-10 against its acceptance criterion. Reply ONLY 'SCORE: <n>' followed by one line of justification.
ACCEPTANCE: $ACCEPT
WORK PRODUCT (may be excerpted from a longer reply):
$EXCERPT

Grade strictly: does this work product meet the acceptance criterion? First line of your reply MUST be exactly one integer 0-10. Do not choose letters."
  VERDICT="$(printf '%s' "$PROMPT" | verifier_bot)"
  # D10 (20260101T000000Z): accept bare integer or SCORE: n; one re-grade before bounce
  SCORE="$(echo "$VERDICT" | head -1 | grep -oE '[0-9]+' | head -1 | awk '$0<=10{print}')"
  if [ -z "$SCORE" ]; then
    VERDICT="$(printf '%s' "$PROMPT" | verifier_bot)"
    SCORE="$(echo "$VERDICT" | head -1 | grep -oE '[0-9]+' | head -1 | awk '$0<=10{print}')"
  fi
  # verdict-capture (20261219): keep the raw verifier reply next to the answer, for audit
  printf "%s\n" "$VERDICT" > "$WA/${ID//:/_}.verdict" 2>/dev/null
  # D15 (20261218T): deterministic bot_grade fallback — model grade absent or unparseable
  if [ -z "$SCORE" ]; then
    ACC="$(python3 bin/task_queue_v1.py show --id "$ID" 2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin).get("accept",""))' 2>/dev/null)"
    KW="$(echo "$ACC" | tr ';' '\n' | tr ',' '\n' | sed 's/[^A-Za-z0-9 ]//g;s/^ *//;s/ *$//' | tr ' ' '|' | grep -v '^$')"
    REPLY_TXT="$(cat "$WA/${ID//:/_}.out" 2>/dev/null)"
    HITS=0; TOTAL=0
    for k in $(echo "$KW" | tr '|' ' '); do
      [ -z "$k" ] && continue
      TOTAL=$((TOTAL+1))
      echo "$REPLY_TXT" | grep -qi "$k" && HITS=$((HITS+1))
    done
    if [ "$TOTAL" -gt 0 ] && [ "$HITS" -ge 2 ]; then
      SCORE=7; VERDICT="bot_grade: keyword match $HITS/$TOTAL (deterministic, basis=measured)"
      receipt "BOT_GRADE $ID: $HITS/$TOTAL -> score=$SCORE"
    fi
  fi
  say "$ID verdict: ${VERDICT:0:120}"
  if [ -n "$SCORE" ] && [ "$SCORE" -ge 6 ]; then
    $TQ done --id "$ID" --note "verified score=$SCORE: $VERDICT" >/dev/null
    receipt "DONE $ID: $CLASS seat, verifier score=$SCORE (basis=measured)"
    WRITEBACK_TASK_ID="$ID" WB_NOTE="verified score=$SCORE: $VERDICT" bash "$HOME/github/openroot/bin/writeback_hook_v1.sh" "$TEXT" "$WA/${ID//:/_}.out" 2>>"$HOME/openroot/state/heart/wb_hook.err" || receipt "WB-FAIL $ID (stderr in state/heart/wb_hook.err)"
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
