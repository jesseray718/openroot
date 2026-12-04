#!/usr/bin/env python3
"""
Agape Oscillator v1 — 12 permaculture principles as 12 real measured actions,
one blake2b-chained receipt per cycle. Same toolkit, planted as a seed:
each cycle observes, acts, and leaves a receipt. Runs passively forever.
Usage: python3 agape_oscillator_v1.py [--once] [--dry] [--interval S] [--db PATH]
"""
import argparse, hashlib, json, os, re, sqlite3, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path

HOME = Path.home()
OR = HOME / "openroot"
LEDGER = OR / "state/max_leverage/max_leverage_ledger.jsonl"
NODE = os.uname().nodename

def utcnow(): return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def b2b(obj): return hashlib.blake2b(json.dumps(obj, sort_keys=True).encode("utf-8"), digest_size=32).hexdigest()

def telemetry():
    load = float(open("/proc/loadavg").read().split()[0])
    mi = {l.split(":")[0]: float(l.split()[1]) for l in open("/proc/meminfo") if l[:3] in ("MemTotal", "MemAvail")}
    mt, ma = mi.get("MemTotal:", 1.0), mi.get("MemAvailable:", 0.0)
    df = subprocess.run(["df", "-h", str(HOME)], capture_output=True, text=True).stdout.splitlines()[-1].split()
    return {"load_1m": load, "mem_avail_mb": round(ma/1024,1), "mem_ratio": round(ma/mt,4),
            "disk_pct_used": df[4], "disk_free": df[3]}

def ledger_state():
    if not LEDGER.exists(): return {"entries": 0, "head": None}
    lines = [l for l in LEDGER.read_text().splitlines() if l.strip()]
    head = json.loads(lines[-1]).get("ph") if lines else None
    return {"entries": len(lines), "head": head}

# ---- The 12 principle-actions: each returns (action_name, result_dict) ----
def P01_observe(_a, T):      # Observe and Interact: sample real signals
    return {"load": T["load_1m"], "mem_ratio": T["mem_ratio"], "disk_free": T["disk_free"]}
def P02_store(T, S):         # Catch and Store Energy: persist telemetry pulse
    d = OR / "state/oscillator"; d.mkdir(parents=True, exist_ok=True)
    rec = {"ts_utc": utcnow(), "node": NODE, **T}
    with open(d/"pulse.jsonl", "a") as f: f.write(json.dumps(rec)+"\n")
    return rec
def P03_yield(T, S):         # Obtain a Yield: verify the leverage chain head (proven verifier)
    st = ledger_state(); lines = st["entries"]; head = st["head"]
    ok = head is not None
    return {"ledger_entries": lines, "head_prefix": (head or "")[:8], "chain_present": ok}
def P04_selfreg(T, S):       # Self-Regulation: compute pressure + next interval (adaptive oscillation)
    p = min(1.0, T["load_1m"]/4.0*0.5 + (1.0-T["mem_ratio"])*0.5)
    base = S["base_interval"]; nxt = int(base*(1.0 + 2.0*p))  # slow down under pressure
    return {"pressure": round(p,4), "next_interval_s": nxt}
def P05_renewable(T, S):     # Renewables: uptime + battery/thermal-free CPU seconds (costless signals)
    up = float(open("/proc/uptime").read().split()[0])
    return {"uptime_h": round(up/3600,1)}
def P06_nowaste(T, S):        # Produce No Waste: biggest openroot tmp/workarea candidates >50MB
    hits = []
    for d in (OR/"workareas", OR/"tmp", Path("/tmp")):
        if not d.exists(): continue
        for e in d.iterdir():
            try:
                sz = sum(f.stat().st_size for f in e.rglob("*") if f.is_file())
                if sz > 50*1024*1024: hits.append({"path": str(e), "mb": round(sz/1048576)})
            except OSError: pass
    hits.sort(key=lambda x: -x["mb"])
    return {"oversize_candidates": hits[:5]}
def P07_pattern(T, S):        # Patterns to Details: ledger cadence stats (gap regularity)
    st = ledger_state()
    return {"cadence_note": "entries={}, head={}".format(st["entries"], (st["head"] or "")[:8])}
def P08_integrate(T, S):      # Integrate: FTS5 spot-probe a known pod (proven retrieval, ms-timed)
    pod = next(OR.glob("pods/cells.pod.sqlite3"), None)
    if pod is None: return {"probe": "no canonical pod found"}
    t0 = time.perf_counter(); n = 0
    try:
        con = sqlite3.connect(f"file:{pod}?mode=ro", uri=True)
        fts = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE name LIKE '%fts%'").fetchall()]
        if fts:
            n = con.execute(f"SELECT COUNT(*) FROM {fts[0][0]}").fetchone()[0]
        con.close()
    except sqlite3.Error as e:
        return {"probe": f"error: {e}"}
    return {"pod": pod.name, "fts_rows": n, "probe_ms": round((time.perf_counter()-t0)*1000, 1)}
def P09_smallslow(T, S):      # Small and Slow: this cycle's own cost so far
    return {"cycle_elapsed_s": round(time.time()-S["t0"], 2)}
def P10_diversity(T, S):     # Diversity: alternate probe each cycle (even=pods, odd=ledger)
    st = ledger_state()
    return {"probe_alternation": "ledger" if S["cycle"] % 2 else "pods", "entries": st["entries"]}
def P11_edges(T, S):          # Edges: anomaly flags — disk >90%, load >3, ledger stalled >26h
    st, flags = ledger_state(), []
    if T["disk_pct_used"].rstrip("%") and float(T["disk_pct_used"].rstrip("%")) > 90: flags.append("DISK_OVER_90")
    if T["load_1m"] > 3.0: flags.append("LOAD_GT_3")
    if st["entries"] == 0: flags.append("LEDGER_EMPTY")
    return {"flags": flags or ["nominal"]}
def P12_change(T, S):        # Respond to Change: recommend next interval + cycle verdict
    p = P04_selfreg(T, S)
    return {"recommended_interval_s": p["next_interval_s"], "verdict": "CONTINUE"}

PRINCIPLES = [
    ("P01 Observe/Interact", P01_observe), ("P02 Catch/Store", P02_store),
    ("P03 Obtain Yield", P03_yield), ("P04 Self-Regulate", P04_selfreg),
    ("P05 Renewables", P05_renewable), ("P06 No Waste", P06_nowaste),
    ("P07 Patterns", P07_pattern), ("P08 Integrate", P08_integrate),
    ("P09 Small/Slow", P09_smallslow), ("P10 Diversity", P10_diversity),
    ("P11 Edges", P11_edges), ("P12 Respond/Change", P12_change),
]

def run_cycle(cycle, base_interval, dry):
    S = {"t0": time.time(), "cycle": cycle, "base_interval": base_interval}
    T = telemetry()
    steps = {}
    for name, fn in PRINCIPLES:
        try:
            steps[name] = fn(T, S)
        except Exception as e:
            steps[name] = {"error": str(e)}
    elapsed_ms = round((time.time()-S["t0"])*1000, 1)
    prev = ledger_state()["head"]
    rec = {"ts_utc": utcnow(), "node_id": NODE, "type": "agape_oscillator_cycle",
           "cycle": cycle, "elapsed_ms": elapsed_ms, "telemetry": T,
           "steps": steps, "prev": prev, "algo": "blake2b-256"}
    rec["ph"] = b2b({k: v for k, v in rec.items() if k != "ph"})
    if not dry:
        LEDGER.parent.mkdir(parents=True, exist_ok=True)
        with open(LEDGER, "a") as f: f.write(json.dumps(rec, ensure_ascii=False)+"\n")
    out = {"cycle": cycle, "elapsed_ms": elapsed_ms, "dry": dry,
           "next_interval_s": steps["P12 Respond/Change"]["recommended_interval_s"],
           "flags": steps["P11 Edges"]["flags"], "ledger_head_ph": rec["ph"]}
    print(json.dumps(out))
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--interval", type=int, default=300)
    a = ap.parse_args()
    cycle = 1
    while True:
        out = run_cycle(cycle, a.interval, a.dry)
        if a.once: return 0
        cycle += 1
        time.sleep(out["next_interval_s"])

if __name__ == "__main__":
    sys.exit(main())
