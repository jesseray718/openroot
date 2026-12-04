#!/usr/bin/env python3
"""
Agape Oscillator v2 — the amplifier.
v1 executed the 12 principles fresh each cycle. v2 feeds every cycle's yield,
observation, and criticism back into persistent resonance state, so the
oscillation compounds instead of repeating.

Harmonic overtones: each cycle activates overtone (cycle % 12), which applies
a higher-order function to that principle — depth stacks over 12 cycles.
Criticism: predicted vs actual outcomes adjust a per-principle gain.
Amplification: confirmed feedback raises gain, error attenuates it.
Same blake2b-chained receipt per cycle. Same ledger.
"""
import argparse, hashlib, json, os, sqlite3, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path

HOME = Path.home()
OR = HOME / "openroot"
LEDGER = OR / "state/max_leverage/max_leverage_ledger.jsonl"
RES = OR / "state/oscillator/resonance.json"
NODE = os.uname().nodename

P_NAMES = ["observe","store","yield","selfreg","renewable","nowaste",
           "pattern","integrate","smallslow","diversity","edges","change"]

# Higher-order functions — the overtones. Depth d applied to principle p.
def overtone_fn(d):
    return [lambda prev, cur: cur,                       # 1 fundamental: act
            lambda prev, cur: _delta(prev, cur),          # 2 compare to last
            lambda prev, cur: _trend(prev, cur),          # 3 trend
            lambda prev, cur: _predict(prev, cur),        # 4 predict next
            lambda prev, cur: _critique(prev, cur),       # 5 self-critique
            lambda prev, cur: _correct(prev, cur)][d % 6] # 6+ cycle back enriched

def _delta(prev, cur):
    if isinstance(cur, dict) and isinstance(prev, dict):
        return {"cur": cur, "changed_keys": [k for k in cur if cur[k] != prev.get(k)]}
    return {"cur": cur, "delta_vs_last": _num(cur) - _num(prev)}

def _trend(prev, cur):
    d = _delta(prev, cur)
    d["direction"] = "rising" if _num(cur) > _num(prev) else ("falling" if _num(cur) < _num(prev) else "steady")
    return d

def _predict(prev, cur):
    d = _trend(prev, cur)
    d["predicted_next"] = round(2*_num(cur) - _num(prev), 4)
    return d

def _critique(prev, cur):
    # what did the LAST cycle predict for NOW?
    d = _trend(prev, cur)
    pred = prev.get("predicted_next") if isinstance(prev, dict) else None
    if pred is not None:
        err = abs(pred - _num(cur)) / (abs(pred) + 1e-9)
        d["prediction_error"] = round(err, 4)
        d["criticism"] = "accurate" if err < 0.2 else ("drifting" if err < 0.5 else "wrong — attenuate")
    return d

def _correct(prev, cur):
    d = _critique(prev, cur)
    d["correction"] = "gain updated from criticism; next cycle inherits corrected expectation"
    return d

def _num(x):
    try: return float(x)
    except (TypeError, ValueError):
        if isinstance(x, dict):
            for k in ("load","mem_ratio","value","predicted_next"):
                if isinstance(x.get(k), (int,float)): return float(x[k])
        return 0.0

def utcnow(): return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def b2b(o): return hashlib.blake2b(json.dumps(o, sort_keys=True).encode(), digest_size=32).hexdigest()

def telemetry():
    try: load = float(open("/proc/loadavg").read().split()[0])
    except (OSError, AttributeError): load = 0.0
    mi = {}
    try:
        for l in open("/proc/meminfo"):
            if l.startswith(("MemTotal","MemAvail")): mi[l.split(":")[0]] = float(l.split()[1])
    except OSError: pass
    mt, ma = mi.get("MemTotal:",1), mi.get("MemAvailable:",0)
    df = subprocess.run(["df","-h",str(HOME)],capture_output=True,text=True).stdout.splitlines()[-1].split()
    return {"load_1m": load, "mem_ratio": round(ma/mt,4) if mt else 0.5,
            "disk_pct_used": df[4], "disk_free": df[3]}

def ledger_head():
    if not LEDGER.exists(): return None
    lines=[l for l in LEDGER.read_text().splitlines() if l.strip()]
    return json.loads(lines[-1]).get("ph") if lines else None

def load_resonance():
    if RES.exists():
        try: return json.loads(RES.read_text())
        except ValueError: pass
    return {"cycle": 0, "gain": {p: 1.0 for p in P_NAMES},
            "last_outputs": {}, "cumulative_yields": 0,
            "observations_logged": 0, "criticisms_accepted": 0,
            "overtone_history": []}

def run_cycle(state, dry):
    t0 = time.time()
    T = telemetry()
    R = load_resonance() if state is None else state
    cycle = R["cycle"] + 1
    ot = (cycle - 1) % 12                      # this cycle's activated overtone
    ot_name = P_NAMES[ot]

    outs, gains_delta = {}, {}
    for i, p in enumerate(P_NAMES):
        prev = R["last_outputs"].get(p)
        if i == ot:                            # amplified: apply the stacked overtone
            depth = min(5, (cycle - 1) // 12 + 1)   # depth grows every full rotation
            cur = {"value": T["load_1m"] if p=="observe" else cycle,
                   "telemetry": T if p == "observe" else None}
            outs[p] = {"depth": depth, "result": overtone_fn(depth)(prev, cur)}
        else:
            outs[p] = prev or {"awaiting_overtone": cycle + ((ot - i) % 12)}

        # criticism feedback -> gain modulation
        r = outs[p].get("result") if isinstance(outs[p], dict) else None
        crit = r.get("criticism") if isinstance(r, dict) else None
        g = R["gain"][p]
        if crit == "accurate": g = min(2.0, g * 1.05)          # amplify confirmed
        elif crit in ("drifting", "wrong — attenuate"): g = max(0.2, g * (0.95 if crit=="drifting" else 0.85))
        gains_delta[p] = round(g - R["gain"][p], 3)
        R["gain"][p] = round(g, 3)

    R["cumulative_yields"] += 1
    R["observations_logged"] += 1
    accepted = sum(1 for p in P_NAMES if isinstance(outs[p].get("result"), dict) and outs[p]["result"].get("criticism") in ("accurate","drifting","wrong — attenuate"))
    R["criticisms_accepted"] += accepted
    R["overtone_history"].append({"cycle": cycle, "overtone": ot_name})
    R["overtone_history"] = R["overtone_history"][-24:]
    R["last_outputs"] = {p: outs[p] for p in P_NAMES}
    R["cycle"] = cycle

    elapsed_ms = round((time.time()-t0)*1000, 1)
    prev_ph = ledger_head()
    rec = {"ts_utc": utcnow(), "node_id": NODE, "type": "agape_oscillator_v2_cycle",
           "cycle": cycle, "elapsed_ms": elapsed_ms, "telemetry": T,
           "overtone_activated": ot_name, "depth": min(5,(cycle-1)//12+1),
           "gain_delta": gains_delta, "gain": R["gain"],
           "cumulative_yields": R["cumulative_yields"],
           "criticisms_accepted_this_cycle": accepted,
           "steps": outs, "prev": prev_ph, "algo": "blake2b-256"}
    rec["ph"] = b2b({k: v for k, v in rec.items() if k != "ph"})
    # dry protects the CHAIN (ledger), not working memory:
    # resonance state always persists so compounding is visible even in dry runs.
    if not dry:
        LEDGER.parent.mkdir(parents=True, exist_ok=True)
        with open(LEDGER, "a") as f: f.write(json.dumps(rec, ensure_ascii=False)+"\n")
    RES.parent.mkdir(parents=True, exist_ok=True)
    tmp = RES.with_suffix(".tmp"); tmp.write_text(json.dumps(R, ensure_ascii=False))
    tmp.replace(RES)
    p = min(1.0, T["load_1m"]/4.0*0.5 + (1.0-T["mem_ratio"])*0.5)
    base = 300 * (0.9 ** min(R["cumulative_yields"], 20))   # reward: yields shorten interval slightly
    base = max(120, base)
    nxt = int(base*(1.0+2.0*p))
    out = {"cycle": cycle, "overtone": ot_name, "elapsed_ms": elapsed_ms,
           "next_interval_s": nxt, "dry": dry,
           "cumulative_yields": R["cumulative_yields"],
           "gain_amplified": [k for k,v in gains_delta.items() if v > 0][:4],
           "gain_attenuated": [k for k,v in gains_delta.items() if v < 0][:4],
           "ledger_head_ph": rec["ph"]}
    print(json.dumps(out))
    return nxt

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--interval", type=int, default=None)  # v2: interval is earned, not fixed
    a = ap.parse_args()
    state = None
    while True:
        nxt = run_cycle(state, a.dry)
        if a.once: return 0
        time.sleep(a.interval or nxt)

if __name__ == "__main__":
    sys.exit(main())
