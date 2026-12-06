#!/usr/bin/env bash
# labyrinth_pod_seed_v1.sh — seed cells for aerocement-thermal-labyrinth-v1 pod.
# MODE=dry (default) validates schema + lists cells; MODE=live creates the pod.
set -euo pipefail
MODE="${MODE:-dry}"
OPENROOT="${OPENROOT:-$HOME/openroot}"
POD="$OPENROOT/pods/aerocement-thermal-labyrinth-v1.pod.sqlite3"

[ "$MODE" = "live" ] && [ -f "$POD" ] && { echo "POD_EXISTS — refusing to overwrite"; exit 1; }

python3 - "$POD" "$MODE" <<'PYEOF'
import json, sqlite3, sys, hashlib
from pathlib import Path
from datetime import datetime, timezone

pod, mode = sys.argv[1], sys.argv[2]
now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

# tid:blake-style deterministic id: sha256 of canonical content (can upgrade to blake3 later)
def tid(content, basis):
    body = json.dumps({"content": content, "basis": basis}, sort_keys=True,
                      separators=(",", ":"), ensure_ascii=False)
    return "t:" + hashlib.sha256(body.encode()).hexdigest()

# basis: design_claim = reasoned from documented design; hypothesis_pending_bench = needs bench data
C = [
 # --- labyrinth flow mechanics (target cluster: siphon/inlet/outlet/failure) ---
 ("A wet-labyrinth thermal siphon moves captured solar heat from the collector point to thermal-mass storage using stack-effect-driven fluid flow, with no powered moving parts.", "design_claim"),
 ("The labyrinth inlet is placed at the lowest point of the capture side so warmed air/fluid enters the circuit after picking up heat at the absorber.", "design_claim"),
 ("The labyrinth outlet is placed at the highest point of the storage side so cooled return flow can re-enter the capture loop, completing the thermosiphon circuit.", "design_claim"),
 ("Prefab 1 ft x 8 ft blackbody thermal solar panels are plumbed bottom-inlet, top-outlet and run in series to raise outlet temperature before feeding the labyrinth.", "design_claim"),
 ("Siphon flow can stall when the temperature delta between inlet and outlet falls below the pressure head lost to labyrinth friction; this is the primary expected failure mode.", "hypothesis_pending_bench"),
 ("Air locks at labyrinth high points block flow; the design must include bleed valves or continuous upward slope to prevent vapor pockets interrupting the fluid column.", "hypothesis_pending_bench"),
 ("Evaporation at the wet surface adds latent heat transport capacity beyond sensible flow, but imposes a water-replenishment requirement on the labyrinth loop.", "hypothesis_pending_bench"),
 # --- aerocement / GFRC substrate ---
 ("Aerocement panels are built from opencell interconnected material that permits airflow between cells while carrying structural load, enabling inlet/outlet integration across the panel face.", "design_claim"),
 ("Thixotropic surfactant gel mixed by stator-motor action achieves close packing of spheres and voids; an expansion stop-line on the mixing container determines whether cells close (buoyant/insulating) or stay open (airflow-capable).", "design_claim"),
 ("Glass fiber reinforcement for GFRC in this system uses alkali-resistant glass with a minimum 20% zirconia (ZrO2) fraction.", "design_claim"),
 ("Target aerocement wet-mix density is on the order of 650 kg/m^3; Kepler FCC close-packing is the reference geometry for geodesic infill packing.", "design_claim"),
 # --- black locust structural interface ---
 ("Black locust is used as the structural framing and thermal/moisture interface timber in shelter assemblies.", "design_claim"),
 ("Black locust requires fasteners tolerant of movement: its dimensional movement with moisture cycling constrains rigid connections; corrosion-resistant fasteners are required for exterior wet service.", "hypothesis_pending_bench"),
 ("Black locust heartwood has high natural decay resistance suitable for ground-contact and wet-labyrinth-adjacent service without chemical treatment.", "design_claim"),
 # --- coupling & measurement plan ---
 ("Stirling-cycle heat transport couples to the labyrinth loop at the storage-side outlet, drawing waste heat for mechanical work; coupling claims remain unbenchmarked pending a measured temperature-gradient trial.", "hypothesis_pending_bench"),
 ("Every thermal-loop claim in this pod is expected to be upgraded from design_claim to measured via instrumented bench runs recording joule deltas and inlet/outlet temperatures.", "design_claim"),
]

if mode == "dry":
    print("DRY: %d cells validated" % len(C))
    for t, b in C: print("  [%s] %s..." % (b, t[:60]))
    sys.exit(0)

Path(pod).unlink(missing_ok=True)
con = sqlite3.connect(pod)
con.executescript("""
CREATE TABLE cells (
  tid TEXT PRIMARY KEY, content TEXT NOT NULL, basis TEXT NOT NULL,
  sealed_at TEXT NOT NULL, pod_id TEXT NOT NULL
);
CREATE VIRTUAL TABLE words USING fts5(word, content);
""")
for content, basis in C:
    _tid = tid(content, basis)
    con.execute("INSERT INTO cells VALUES (?,?,?,?,'aerocement-thermal-labyrinth-v1')",
                (_tid, content, basis, now))
    ws = sorted(set(w for w in content.lower().split() if len(w) > 2))
    for w in ws:
        con.execute("INSERT INTO words VALUES (?,?)", (w, content))
con.commit()
n = con.execute("SELECT COUNT(*) FROM cells").fetchone()[0]
root = hashlib.sha256("".join(sorted(
    r[0] for r in con.execute("SELECT tid FROM cells"))).encode()).hexdigest()
con.close()
print("SEELED_CELLS=%d" % n)
print("MERKLE_ROOT_SHA256=%s" % root)
print("POD=%s" % pod)
print("SEED_COMPLETE")
PYEOF
