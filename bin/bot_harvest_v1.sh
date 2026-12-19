#!/usr/bin/env bash
set -uo pipefail
# Detects recurring task SHAPES in the queue + healer WORKLOG. Pure SQL, zero model calls.
# Recurrence >= RECURRENCE_MIN of the same shape = a deterministic function is hiding there.
# Emits BOT-CANDIDATE receipts and enqueues coder tasks to build the bot.
# Doctrine: gate first (dry lists candidates, enqueues nothing); receipts after.

MODE="${MODE:-dry}"
RECURRENCE_MIN="${RECURRENCE_MIN:-3}"
TQ="python3 $HOME/openroot/bin/task_queue_v1.py"
LOG="$HOME/openroot/state/heart/WORKLOG.md"
OUT="$HOME/openroot/state/bots/candidates.tsv"
UTC(){ date -u +%Y-%m-%dT%H:%M:%SZ; }
say(){ echo "[$(UTC)] $*" ; }

# ---- SHAPE KEY: strip timestamps, hashes, pids, ports, numbers -> leave the verb skeleton ----
shape(){ printf '%s' "$1" | sed -E \
  's/[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:]+Z//g;
   s/[0-9a-f]{8,}//g; s/:[0-9]{4}/:PORT/g; s/pid [0-9]+/pid N/g;
   s/[0-9]+(\.[0-9]+)?(s|GB|ms|%|J)//g; s/ +/ /g' | cut -c1-80; }
export -f shape

# ---- 1. Harvest queue rows (all history, every status) ----
QD="$HOME/openroot/state/crew/task_queue.sqlite"
SD="$HOME/openroot/state/bots/shapes.tsv"
touch "$SD"

python3 - "$QD" "$SD" <<'PYEOF'
import sqlite3, sys, re
q, sd = sys.argv[1], sys.argv[2]
def shape(t):
    t = re.sub(r'\d{4}-\d{2}-\d{2}T[\d:]+Z','',t)
    t = re.sub(r'[0-9a-f]{8,}','',t)
    t = re.sub(r':[0-9]{4}',':PORT',t)
    t = re.sub(r'(?:\d+\.?\d*)(?:s|GB|ms|%|J)','',t)
    return re.sub(r'\s+',' ',t).strip()[:80]
c = sqlite3.connect(f"file:{q}?mode=ro", uri=True)
with open(sd,"w") as f:
    for (text,) in c.execute("SELECT text FROM tasks"):
        f.write(shape(text)+"\t"+text+"\n")
# also fold in healer WORKLOG receipt lines
try:
    with open("/home/jesse/openroot/state/heart/WORKLOG.md") as wl:
        with open(sd,"a") as f:
            for l in wl:
                if "autohealer:" in l or "dispatch:" in l:
                    f.write(shape(l)+"\t"+l.strip()+"\n")
except FileNotFoundError: pass
print(f"[SHAPE-DB] built {sd}")
PYEOF

# ---- 2. GROUP BY shape, count recurrences ----
python3 - "$SD" "$RECURRENCE_MIN" "$OUT" <<'PYEOF'
import collections, sys
sd, rmin, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
groups = collections.defaultdict(list)
for line in open(sd):
    s, _, text = line.partition("\t")
    if s.strip(): groups[s].append(text)
cands = {s:v for s,v in groups.items() if len(v) >= rmin}
with open(out,"w") as f:
    for s,v in sorted(cands.items(), key=lambda kv:-len(kv[1])):
        f.write(f"{len(v)}\t{s}\n")
print(f"[CANDIDATES] {len(cands)} shapes recur >= {rmin}x:")
for s,v in sorted(cands.items(), key=lambda kv:-len(kv[1])):
    print(f"  {len(v)}x  {s[:70]}")
PYEOF

# ---- 3. live mode: enqueue bot-builder tasks for each new candidate ----
if [ "$MODE" = live ]; then
  SEEN="$HOME/openroot/state/bots/candidates.seen"
  touch "$SEEN"
  NEW=0
  while IFS=$'\t' read -r COUNT SHAPE; do
    MARK="$(printf '%s' "$SHAPE" | sha256sum | cut -c1-16)"
    grep -q "$MARK" "$SEEN" && continue
    echo "$MARK" >> "$SEEN"
    $TQ enqueue --class coder \
      --origin "bot-harvest v1 recurrence detector" \
      --accept "emitted script passes bash -n + 3 dry runs, output matches all $COUNT historical examples, verifier score >= 6" \
      --text "BOT-BUILDER: this task shape occurred ${COUNT}x. Write a deterministic bash script (a BOT) that maps this shape's input to its output. Shape: ${SHAPE}. Historical examples in $SD (grep the shape). Style: MODE=dry gated, receipts to heart WORKLOG, Termux-safe (\$HOME tmp, no /tmp)." \
      >/dev/null && NEW=$((NEW+1))
    say "BOT-CANDIDATE enqueued: ${COUNT}x ${SHAPE:0:60}"
    echo "- $(date -u +%FT%TZ) bot-harvest: BOT-CANDIDATE ${COUNT}x ${SHAPE:0:60}" >> "$LOG"
  done < "$OUT"
  say "bot-harvest live: enqueued $NEW new bot-builder tasks"
else
  say "DRY: candidates listed above; rerun MODE=live to enqueue bot-builder tasks"
fi
