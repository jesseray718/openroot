#!/usr/bin/env python3
# emergence_probe_v1.py — self-improving probe of system-wide cohesion + synergy
# Ledger: JSONL, hash-chained (blake2b-256, honestly labeled per 2026-12-03 doctrine).
import datetime
import hashlib
import json
import os
import random
import subprocess
import sys

HOME = os.path.expanduser(os.environ.get("OPENROOT_DIR", "~/openroot"))
LEDGER = os.path.join(HOME, "emergence/question_bank.jsonl")
STATE = os.path.join(HOME, "emergence/bank_state.json")


def b2(s: str) -> str:
    return hashlib.blake2b(s.encode("utf-8"), digest_size=32).hexdigest()


DEFAULT_BANK = [
    {
        "id": "e01",
        "gen": 1,
        "fitness": 0.5,
        "theme": "cohesion",
        "q": "Which two components of this system, composed together, produce a capability NEITHER has alone? Cite both by artifact path and name the emergent capability precisely.",
    },
    {
        "id": "e02",
        "gen": 1,
        "fitness": 0.5,
        "theme": "unpredicted_value",
        "q": "Name one thing the system did this week that was never designed, planned, or specified — and trace the causal chain of parts that made it possible.",
    },
    {
        "id": "e03",
        "gen": 1,
        "fitness": 0.5,
        "theme": "fractal_branching",
        "q": "Where does the same structural pattern repeat at two different scales in this system (hash-seal->chain, chain->ledger, ledger->anchored tip)? Identify one repetition NOT yet exploited.",
    },
    {
        "id": "e04",
        "gen": 1,
        "fitness": 0.5,
        "theme": "map_edges",
        "q": "Which two sealed tidbits COULD compose but currently have no S/A/D edge between them? Propose the edge (Source meets Destination) and predict what new outcome it unlocks.",
    },
    {
        "id": "e05",
        "gen": 1,
        "fitness": 0.5,
        "theme": "statistics_of_emergence",
        "q": "Given linked_nodes/total_nodes and longest_chain from the S/A/D graph: is this system's composition still accelerating, linear, or saturating? Defend with two measured numbers.",
    },
]

MUTATIONS = [
    ("sharpen", "Restate with a specific artifact sha or cell tid instead of a category."),
    ("constrain", "Forbid naming the same pair as any prior generation; find a new pair."),
    ("invert", "Ask the opposite: where does composition DESTROY value or add friction? Measure the loss."),
    ("scale", "Re-ask at the next composition ladder level (functions->systems->infrastructure)."),
    ("ground", "Require the answer to cite a file path that exists NOW; verify-or-die."),
]


def load_bank():
    if os.path.exists(STATE):
        with open(STATE, "r", encoding="utf-8") as f:
            return json.load(f)
    return [dict(item) for item in DEFAULT_BANK]


def save_bank(bank):
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(bank, f, indent=2)
        f.write("\n")


def ask_model(q: str):
    env = dict(os.environ, QPIPE_QUESTION=q)
    qp = os.path.join(HOME, "bin/query_pipeline.py")
    try:
        r = subprocess.run(
            [sys.executable, qp, "ask"],
            capture_output=True,
            text=True,
            env=env,
            timeout=700,
        )
        if r.returncode != 0:
            return f"ERROR: rc={r.returncode} {(r.stderr or '').strip()[:200]}", []
        raw = (r.stdout or "").strip()
        if not raw:
            return "ERROR: empty stdout", []
        data = json.loads(raw)
        return str(data.get("answer", "")), list(data.get("route", []) or [])
    except Exception as e:
        return f"ERROR: {e}", []


def score(answer: str, routes) -> float:
    if answer.startswith("ERROR:"):
        return 0.0
    s = 0.0
    if len(answer) > 80:
        s += 0.25
    markers = ("bin/", "ledger/", "pods/", "bench/", ".py", ".sh", ".sqlite3", "tid", "sha")
    if any(m in answer.lower() for m in markers):
        s += 0.35
    if routes:
        s += 0.20
    if not any(neg in answer.lower() for neg in ("not specified", "insufficient", "cannot determine")):
        s += 0.20
    return round(min(1.0, s), 4)


def mutate_question(item: dict) -> dict:
    mut_name, mut_instr = random.choice(MUTATIONS)
    nxt = dict(item)
    nxt["gen"] = int(item.get("gen", 1)) + 1
    nxt["last_mutation"] = mut_name
    nxt["q"] = f"{item['q'].rstrip()} [{mut_name}: {mut_instr}]"
    return nxt


def append_ledger(entry: dict):
    lines = []
    if os.path.exists(LEDGER):
        with open(LEDGER, "r", encoding="utf-8") as f:
            lines = [ln.strip() for ln in f if ln.strip()]
    prev_ph = json.loads(lines[-1]).get("ph") if lines else None
    rec = dict(entry)
    rec["hash_algo"] = "blake2b-256"
    rec["prev"] = prev_ph
    rec["ph"] = b2(json.dumps({k: v for k, v in rec.items() if k != "ph"}, sort_keys=True))
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    return rec["ph"]


def main():
    bank = load_bank()
    results = []
    for item in bank:
        ans, routes = ask_model(item["q"])
        sc = score(ans, routes)
        item["fitness"] = sc
        results.append((item["id"], sc, len(routes), ans[:120]))

    weakest_idx = min(range(len(bank)), key=lambda i: bank[i].get("fitness", 0.0))
    bank[weakest_idx] = mutate_question(bank[weakest_idx])
    save_bank(bank)

    ph = append_ledger({
        "ts": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mutated_id": bank[weakest_idx]["id"],
        "mutated_gen": bank[weakest_idx]["gen"],
        "scores": [{"id": r[0], "score": r[1], "routes": r[2]} for r in results],
    })
    for qid, sc, n_rt, head in results:
        print(f"{qid} score={sc:.2f} routes={n_rt} | {head}")
    print(f"mutated={bank[weakest_idx]['id']} -> gen={bank[weakest_idx]['gen']} | ph={ph[:16]}")


if __name__ == "__main__":
    main()
