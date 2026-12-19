#!/usr/bin/env bash
set -uo pipefail
# crew_launch_v1.sh <role>  - load that specialist seat (killing any other crew seat first)
ROLE="${1:?usage: crew_launch_v1.sh <coder|verifier|synthesizer|analyst>}"
ROSTER="$HOME/openroot/state/crew/roster.json"
CREW_PORTS="8010 8012 8014 8016"

python3 - "$ROLE" <<'PYEOF'
import json, os, sys
r = json.load(open(os.path.expanduser("~/openroot/state/crew/roster.json")))
role = sys.argv[1]
port = {v["role"]: k for k, v in r["seats"].items()}[role]
pin = r["pins"][role]
import hashlib
h = hashlib.sha256(open(os.path.join(os.path.expanduser("~/models-crew"), pin["file"]),'rb').read()).hexdigest()
if h != pin["sha256"]:
    print(f"REFUSED: pin mismatch for {role} (expected {pin['sha256'][:16]}, got {h[:16]}) - model drifted, re-fetch")
    sys.exit(1)
print(f"{port} {pin['file']}")
PYEOF
read -r PORT FILE < <(python3 - "$ROLE" <<'PYEOF'
import json, os, sys
r = json.load(open(os.path.expanduser("~/openroot/state/crew/roster.json")))
role = sys.argv[1]
port = {v["role"]: k for k, v in r["seats"].items()}[role]
print(port, r["pins"][role]["file"])
PYEOF
)

# doctrine: one crew seat warm at a time - kill any other crew port
for P in $CREW_PORTS; do
  [ "$P" = "$PORT" ] && continue
  pkill -f "llama-server.*--port $P" 2>/dev/null && echo "[SEQ] unloaded crew seat :$P" || true
done

nohup llama-server -m "$HOME/models-crew/$FILE" --host 127.0.0.1 --port "$PORT" \
  --ctx-size 8192 --threads 6 > "$HOME/logs/llama$PORT.log" 2>&1 &
echo "[LAUNCH] $ROLE seat :$PORT warming (max 300s)"
for i in $(seq 1 30); do
  sleep 10
  curl -s -m 3 "http://127.0.0.1:$PORT/health" 2>/dev/null | grep -q ok && { echo "[HEALTHY] $ROLE on :$PORT after $((i*10))s"; exit 0; }
done
echo "[TIMEOUT] $ROLE failed to become healthy: tail -20 $HOME/logs/llama$PORT.log"
exit 1
