#!/usr/bin/env bash
set -uo pipefail
# HEARTBEAT SUPERVISOR v2 - rebuilt after v1 was lost in tree sweeps.
# Lessons baked in: lives in the repo (migration-proof); logs every leg with
# START/DONE so a hang is visible; bounded per-leg timeout; state in ~/openroot.

STATE="$HOME/openroot/state/heart"
mkdir -p "$STATE"
SLOG="$STATE/supervisor.log"
WLOG="$STATE/WORKLOG.md"
CYCLE_FILE="$STATE/cycle.count"
LEGS=(pulse osc gauntlet cappass autonomy)
LEG_TIMEOUT="${LEG_TIMEOUT:-900}"

utc(){ date -u +%Y-%m-%dT%H:%M:%SZ; }
log(){ echo "$(utc) $*" | tee -a "$SLOG"; }
receipt(){ log "$*"; echo "- $(utc) supervisor: $*" >> "$WLOG"; }

# single-instance guard: a live previous instance means exit, not duplicate
if pgrep -f 'heartbeat_supervisor' | grep -v "^$$\$" >/dev/null 2>&1; then
  OTHERS="$(pgrep -fa heartbeat_supervisor | grep -v "^$$" | wc -l)"
  [ "$OTHERS" -gt 0 ] && { log "SKIP start (already active)"; exit 0; }
fi

CYCLE=$(( $(cat "$CYCLE_FILE" 2>/dev/null || echo 0) + 1 ))
echo "$CYCLE" > "$CYCLE_FILE"
log "CYCLE $CYCLE BEGIN"

run_leg(){
  local LEG="$1"
  # v2 leg map: use whichever tool exists at these canonical locations
  case "$LEG" in
    pulse)    BIN="$HOME/github/openroot/bin/pulse.sh" ;;
    osc)      BIN="$HOME/openroot/bin/pod_oscillator_v1.sh" ;;
    gauntlet) BIN="$HOME/openroot/bin/pod_gauntlet_v1.sh" ;;
    cappass)  BIN="$HOME/github/openroot/bin/capability_pass_v1.sh" ;;
    autonomy) BIN="$HOME/github/openroot/bin/hub_autonomy_v2.sh" ;;
  esac
  if [ ! -f "$BIN" ]; then log "SKIP $LEG (tool not found at $BIN)"; return 0; fi
  log "START $LEG"
  if timeout "$LEG_TIMEOUT" bash "$BIN" >>"$STATE/leg_$LEG.log" 2>&1; then
    log "DONE $LEG"
  else
    log "LEG-FAIL $LEG (timeout or nonzero) - receipted"
    receipt "LEG-FAIL $LEG"
  fi
}

for LEG in "${LEGS[@]}"; do run_leg "$LEG"; done
log "CYCLE $CYCLE END"
receipt "cycle $CYCLE complete"
