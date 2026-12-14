# FTS5 Harvest Formula — pod_oscillator_v1

Algorithm: bin/pod_oscillator_v1.sh (PR #241, squash bd60ba0, 2026-12-14)

## Formula
- YIELD_PCT  = 100 x (questions with >=3 pod FTS5 hits) / questions
- THIN       = questions with <=1 pod hit -> coverage_gaps.jsonl -> cheater pods next cycle
- LATENCY_MS = sum(per-question ms) / questions  (pure FTS5, 0 model calls, ~0 J)
- PCT_GROWTH = YIELD_PCT(cycle n) - YIELD_PCT(cycle n-1)   <- the compounding curve

## Repeat procedure
MODE=dry bash bin/pod_oscillator_v1.sh   -> prints HARVEST line + route_stats.json
Anyone with the repo and the pods can reproduce the number. No model, no network.

## Baseline receipt (basis=measured, optiplex3060, 2026-12-14 UTC)
- cycle 0 (during concurrent sha256 walk): YIELD 95.26%, 614.33 ms/q, 1.5 q/s
- cycle 1 (quiet disk):                    YIELD 95.26%, 25.14 ms/q, 39.5 q/s
- 117 pods scanned, 253 questions, thin_count=0
- Contention finding: identical corpus+questions, 24x latency delta purely
  from disk competition -> heavy walks and FTS5 harvests must not overlap
  (cron schedule reflects this: hub_autonomy 02:17, oscillator :23 every 4h).
- Chain: vault sessions chain, verify_sessions_v1.py, chain=INTACT.
