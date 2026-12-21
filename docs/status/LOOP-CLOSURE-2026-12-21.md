# Loop Closure Status — AI Hybrid Loop (LOOP_SPEC v1.1)

**Date:** 2026-12-21 · **Scope:** LOOP_SPEC v1.1 phases 0–6 · **Tracker:** [#276](https://github.com/jesseray718/openroot/issues/276) · **Baseline:** `main` @ `369e534` (after #275)

## What "closing the loop" means here

LOOP_SPEC v1.1 defines a strict order of operations — six phases, no step before its precondition holds. The loop is **closed for a given cycle** when:

1. every phase runs and writes receipts (sha256-tagged, basis-labeled),
2. the whole cycle exits 0 — recall MISSes and ATTESTED theorems are data, not failures; silence or fabrication is the only failure,
3. `PATHWAYS.md` regenerates diff-clean from the sealed pathway cache,
4. and a second party can replay the same phases on their own hardware using only this repository.

This document separates **mechanics closed** (the phase exists, its artifacts are tracked, its verifier is in CI) from **cycle evidence open** (no single dated run yet carries all-phase receipts). It will be re-derived from the next full cycle — this file is evidence, not aspiration; correct it by appending, never by rewriting history.

## Gate table

| # | Phase (LOOP_SPEC v1.1) | Implements | Evidence in repo today | Closure gate | Status |
|---|---|---|---|---|---|
| 0 | interface discovery | Discovery block in `bin/run_ai_hybrid_loop_v2.sh`: census of FTS pods (`~/.local/state/openroot-fulltext-v2`), `$HOME/pods`, data fallbacks; Ollama `/api/tags` probe; written into `RUN_RECEIPT.md` and `travel.json` | v2 driver source; `bin/env_map.py` | every run's receipt carries the discovery block | mechanics CLOSED |
| 1 | friction scan | `python3 bin/friction_observer_v1.py --write-ledger data/friction_ledger.jsonl --json data/friction_report.json` (sealed pathway #1) | `data/friction_ledger.jsonl` tracked (10.8 KB); observer in `bin/` | post-cycle re-run appended, never rewritten | mechanics CLOSED · cycle OPEN |
| 2 | question travel | FTS5 retrieve → Ollama ground: inline in the v2 driver; bench-grade sealed path `bin/loop_e2e_v2.py ask` (evidence `[E1..]` citations, unsupported-number check, chained receipt with prev-link); `bin/query_pipeline.py ask` | driver + `loop_e2e_v2.py` (ask/replay) sources | >= 3 fresh questions, recall recorded as data, no retry-loop | mechanics CLOSED · cycle OPEN |
| 3 | fractal pod verification | DERIVED vs ATTESTED classification; `bin/recompute_pathway_attest.py`; `bin/verify_pathway_chain.py` (+v2); `tests/test_pathway_verifier.py` | verifier OK at epoch `20261221T004432Z` ([docs/verification-status.md](../verification-status.md)); CI runs it | every claimed theorem classified DERIVED or ATTESTED within the cycle | verifier CLOSED · cycle OPEN |
| 4 | pathway cache | `bin/pathway_cache_v1.py` → `data/pathway_cache.jsonl`; parent seq must be a resolved integer from `tail -1`, never a literal placeholder | cache tracked (3.2 KB) | cache (and friction ledger if chain-shaped) covered by `scripts/check_tracked_chains.py` | mechanics CLOSED · checker OPEN |
| 5 | regenerate PATHWAYS.md | `python3 bin/pathway_cache_v1.py export-md PATHWAYS.md` — idempotent, never hand-edited | [PATHWAYS.md](../../PATHWAYS.md): 4 sealed pathways (#1–#4, newest 2026-11-05) | post-cycle regen produces a zero diff | mechanics CLOSED · cycle OPEN (stale since Nov 5) |
| 6 | auto dossier | `bin/autodossier.py`, `bin/autodossier_loop.py`, `bin/autodossier_sealed_cycle_v6.sh`, `bin/optiplex_auto_dossier.sh` | scripts present; dossier/OTS pipeline operational per README | one dossier compiling this cycle's receipts **with classification counts** (DERIVED vs ATTESTED), sealed | OPEN |

## Cross-cutting verification (measured)

| Check | Evidence | State |
|---|---|---|
| Tracked ledger chains | `scripts/check_tracked_chains.py` — 5 tracked JSONL chains OK, incl. `ledger/newton_chain.jsonl` (2,567 entries), epoch `20261221T004432Z` | CLOSED for tracked chains · cache coverage OPEN |
| Cross-node digest verification | `SHA256SUMS.20261221T004432Z.txt` verified `OK` on `optiplex3060` + Termux ([docs/verification-status.md](../verification-status.md)) | CLOSED for that epoch |
| OpenTimestamps anchoring | 3 snapshots with detached `.ots` proofs; 0/3 Bitcoin-confirmed; `openroot-ots-upgrade.timer` active, confirmations land PR-gated | OPEN (pending is expected, not a failure) |
| Zero-recompute replay | `bin/loop_e2e_v2.py replay` — verdict EXACT / PINNED / DIVERGED with `model_calls=0`; DIVERGED exits 3 and refuses reuse; `--tamper` exits 2 | CLOSED on hub · OPEN on a15 (keeper unblock: `pip install huggingface_hub[cli]` in Termux) |
| Node sync | Micro-Mirror rule: converge on canonical state hash; mismatch parks in the friction ledger, never blind-push | rule CLOSED in spec · fleet-wide proof OPEN |

## Reproduce the verification half on any machine (~10 min, no GPU, no LLM)

Every command below is transcribed from LOOP_SPEC.md, sealed pathway #1, the PATHWAYS.md header, or script sources at `369e534`. Run inside your clone: all phases append to **your** local ledgers — that is the loop working, not a side effect. Python 3 stdlib is sufficient for this half; the full dependency list is in `requirements-ci.txt`.

```bash
git clone https://github.com/jesseray718/openroot && cd openroot

# 0. gates before builders — the suite must pass before anything else runs
python3 -m unittest discover -s tests -p "test_*.py" -v

# tracked ledger chains (phases already sealed by the maintainer)
python3 scripts/check_tracked_chains.py
PYTHONPATH=. python3 -m unittest tests.test_pathway_verifier -v      # phase-3 verifier

# phase 1 — friction scan to SCRATCH paths first (repo data files are load-bearing)
python3 bin/friction_observer_v1.py --write-ledger /tmp/friction_ledger.jsonl \
        --json /tmp/friction_report.json

# phase 5 — idempotence proof: the regenerated artifact must match byte-for-byte
python3 bin/pathway_cache_v1.py export-md /tmp/PATHWAYS.regen.md
diff PATHWAYS.md /tmp/PATHWAYS.regen.md && echo "REGEN CLEAN"
```

## Add the retrieval half (needs Ollama at 127.0.0.1:11434 + an FTS5 pod)

```bash
# the drivers assume the repo lives at ~/openroot (see setup-optiplex.sh); clone accordingly
# build pods if you have none: bin/build_knowledge_pods_v2.sh, bin/load_bundle_fts5.py
MODELS_TRY=qwen2.5:1.5b NQ=2 bash bin/run_ai_hybrid_loop_v2.sh    # phases 0–2 + PoPW seal; receipts in data/outbox/ai_hybrid_loop/<TS>/

# sealed Q&A with evidence checks, then zero-recompute replay
python3 bin/loop_e2e_v2.py ask "your question" --model qwen2.5:1.5b \
        --db "$HOME/openroot_data/sad_tidbits_fts5.sqlite3"
python3 bin/loop_e2e_v2.py replay corpus/bench/loop_e2e_receipt-<TS>.json           # expect verdict=EXACT, model_calls=0
python3 bin/loop_e2e_v2.py replay corpus/bench/loop_e2e_receipt-<TS>.json --tamper  # expect TAMPERED, exit 2
```

A third party running the first block and reporting the result here (even a failure) closes the reproduction gate in #276. Negative results are published identically to positive ones.

## Adapt it to your own project

The loop is six phases over append-only receipts; nothing in it is specific to aerocement. Keep the seven invariants, swap the payloads:

| Invariant (do not change) | What it protects |
|---|---|
| Append-only ledgers; corrections append, never delete (N16) | auditability after the fact |
| Every phase writes a sha256-tagged receipt | "it ran" is provable, not asserted |
| Exit 0 = attempted + receipts (misses are data); exit 1 = could not execute | silence and fabrication are the only failures |
| Regenerated artifacts are never hand-edited | documentation cannot drift ahead of the ledger |
| Basis labels: `measured` / `hypothesis_pending_bench` / `ATTESTED` | integrity claims stay separated from truth claims |
| Sealed (question, evidence, answer) replays with zero model calls | weak devices verify strong devices |
| Nodes converge by canonical hash; divergence parks, never blind-push | no silent mutation of shared state |

| Your project | OpenRoot equivalent to swap |
|---|---|
| Your docs / knowledge base | SQLite/FTS5 pods (`$HOME/pods`, `bin/load_bundle_fts5.py`) |
| Your domain vocabulary | the `prefer` term-boost list in `bin/run_ai_hybrid_loop_v2.sh` |
| Your work journal | PoPW ledger (`bin/popw_thermal_ledger.py`) or the Newton chain |
| Your weak verification device | the a15/Termux node — any phone, Pi, or spare laptop |
| Your timestamp authority | OpenTimestamps calendar + `openroot-ots-upgrade.timer` |
| Your recurring chores | friction ledger + `bin/bot_harvest_v1.sh` recurrence miner |

## Next gates (owner, in order)

1. Run one full dated cycle on `optiplex3060` — phases 0–6 receipts in `data/outbox/ai_hybrid_loop/<TS>/`, `NQ>=3`, exit 0.
2. Extend `scripts/check_tracked_chains.py` to the cache/ledger files that are hash-chained.
3. Regenerate `PATHWAYS.md` post-cycle; commit only the regenerated diff.
4. Auto dossier with classification counts; seal it.
5. a15 keeper replay → verdict EXACT receipt on the phone.
6. OTS confirmations 3/3 → timer opens the PR.
7. File third-party reproduction results on #276.

*Honesty boundary: this table classifies mechanics vs. evidence as of `369e534`. Hash chains and digests prove integrity and provenance — never physical or factual truth.*
