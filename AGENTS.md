
## OpenRoot Universal Pipeline (mandatory operating context)

Location: ~/bin/universal_pipeline  (state: ~/bin/universal_pipeline/state/)

Deterministic tools - run these FIRST, then interpret:
- synergy_status_v1.py [--compact]  : 4-line invariant status
- hub_query_v1.py TERM --limit N    : federated FTS query over the global hub
- fts_hub_v2.py --no-hashes --max-pod-mb 128 --pod-seconds 10 : resumable hub build
- fts_repair_v1.py --sweep          : clear fts_error entrypoints safely
- hub_incremental_night_v1.sh       : repair + hub build + relay capture (locked)
- hermes_bridge_v1.sh CARD [args]   : evidence-in, synthesis-out (status|query|refresh|round9)
- capture_relay_v1.sh               : evidence log -> /tmp/hermes_relay_*.log

Invariants (never violate):
1. /home/jesse/hermes_out/round9 is HELD (owner root:root). No writes until the
   operator pastes canonical section-2 and authorizes. Read-only checks only.
2. Source pods are opened only with mode=ro&immutable=1 for indexing/querying.
3. Secret-flagged pods (pod_secret_excludes list, 24 entries) are never indexed.
4. compost.db is a 0-byte decoy; the real mistakes DB is ~/openroot/data/mistakes.db
   (accessed through the mistake engine with its SQLite header guard).
5. All pipeline writes go under ~/bin/universal_pipeline/state/ or /tmp.
6. Deterministic tool output outranks model memory; cite (pod_path, locator).

Response style: VERDICT / ISSUES / NEXT ACTIONS (max 3).
