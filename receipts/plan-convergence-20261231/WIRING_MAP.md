# PHASE 1 — Wiring Map: Synergetic Integration of Every FTS5 Component

Date: 2026-12-31 · basis=measured unless labeled · Workspace: ~/github/openroot (canonical)

## Classification legend
ACTIVE = process/data flowing now · DORMANT = present+healthy, not scheduled/triggered ·
SINGLE-PURPOSE = works, but narrow role or misplaced; smallest patch named.

## Component census (all locations verified by find/grep this session)

FTS5 RETRIEVAL LAYER
- federated hub `~/bin/universal_pipeline/state/openroot_all_fts_hub.sqlite3` — ACTIVE
  (856 ok entrypoints, 68,832 docs; synergy_status 4/4 files match, mistakes parity 394/69/69)
- `bin/fts5_bm25_dossier.py` + `_v2.py`, `bin/fts5_stopword_dossier_seal.py` — ACTIVE-as-tools,
  invoked ad hoc; no standing caller → wire into crew_dispatch dossier_for() path (already has
  TODO comment "THIN check before model call" in crew_dispatch_v1.sh header — doctrine says
  FTS-first; patch: call bm25_dossier before every seat call).
- `~/fts_dossier_v2.py`, `~/fts_bot_v1.py`, `~/fts_bot_v2.py`, `~/fts_bot_v3.py` — SINGLE-PURPOSE
  and MISPLACED (home root, outside bin/). Their outputs exist (workareas/golden-ask-*/
  fts_bot_answer.json, Dec 7–8). Patch: symlink or copy into bin/, add one-line manifest entry;
  do NOT rewrite internals.
- `bin/flood_harvest_v1.sh`, `bin/flood_harvest_v2.py` — DORMANT (no recent artifacts found in
  walk; harvest leg of oscillator). Patch: attach to pod_oscillator cycle 3 (harvest stage).
- golden pods `~/openroot/pods/golden/*-v2.pod.sqlite3` (algorithm/answers/blake2b/cached/
  canonical/evidence/file/fts5-v2) + `golden_sealed_precompiled_packets.sqlite3` (22 keyword
  packets w/ bm25, sha256, density_score cols) — ACTIVE (indexed in hub; pulse query 3,963 hits).
- DERIVED pods: `pods/derived/kw_golden_v1.sqlite3` (kw_fts, 132,301 rows, cols kw/sha256/text)
  and `golden_union_v3.sqlite3` (cf 1,368 / cf_v 9,666 / cs 1,368) — ACTIVE assets; kw_fts is the
  keyword-cluster recall layer. Phase 0 GAP "kw_golden schema" RESOLVED: it exists, named
  kw_golden_v1.sqlite3 (see GROUNDING_REPORT corrections).

MODEL CREW
- seats: :8010 DEAD (connection refused, measured). LIVE: 127.0.0.1:8085 and :39091, both HTTP
  {"status":"ok"}, no "Loading model" warmup body, both serving
  `Huihui-Qwen3.5-9B-abliterated-Q4_K_M` (/v1/models measured). 39091 model_path confirms HF-cache
  snapshot GGUF. ollama :11434 also ALIVE (qwen3.5:9b, qwen2.5:3b).
- `~/openroot/state/crew/roster.json` EXISTS (Phase 0 missed it — find-root-depth bug; corrected):
  seats 8010 coder / 8012 verifier / 8014 synthesizer / 8016 analyst, comment "hash pins
  authoritative, filenames cosmetic | 20261219: all roles pinned to the one Qwen3.5-9B".
- PIN INTEGRITY CHECK [measured]: roster pins `Qwen_Qwen3.5-9B-Q4_K_M.gguf` sha256
  d784ce9eda1a5a7b51e8f705…; on-disk models-crew file hashes IDENTICAL (MATCHES-PIN).
  BUT the live seats serve the ABLITERATED GGUF (sha bb30f918bfeb0b31…, differs from pin).
  => crew_dispatch identity gate (/props grep $FILE) would declare IMPOSTOR on a roster seat.
  Smallest patch (operator decision required): either (a) re-pin roster to abliterated sha
  bb30f918… (brief constraint #1 declares abliterated the corpus-only seat → consistent), or
  (b) relaunch pinned non-abliterated file on 8010/8014/8016 via crew_dispatch. Do not run both.
- `bin/crew_dispatch_v1.sh` — DORMANT-by-port: expects CREW_PORTS 8010/8014/8016 (+8012 verifier
  in-flow, ONE_PORT=8018 fallback via systemd llama-9b.service). Uses curl internally (lines
  51–53, 147–148) — NOTE: banked rule forbids curl POSTs to llama-server in THIS shell's
  scripted paths; health GETs via curl are lower-risk but urllib remains canonical for new code.
  Patch: point CREW_PORTS at live seats OR bring up systemd unit; add MODE=live gate diff print.
- `bin/crew_warm_keep_v1.sh`, `crew_launch_v1.sh`, `crew_fetch_v1.sh`,
  `crew_intake_receipts_v1.sh`, `model_roster_v1.sh` — DORMANT tooling around dispatch.

TASK QUEUE
- `bin/task_queue_v1.py` — ACTIVE-historic: stats shows encoder DONE=19, BOUNCED=2; lifecycle
  QUEUED→claimed→DONE/BOUNCED, blake2b ids, acceptance-check column. Patch: enqueue the six
  claim-validation targets (Phase 6 CV rows) as its first live workload; `stats` is the health line.

WRITEBACK PROMOTER
- REAL writeback dir is `~/openroot/pods/writeback/` (NOT ~/pods/writeback — Phase 0 probed the
  wrong root; corrected): graded_answers_v1/v2/v3.pod.sqlite3 exist; v3 has cells=13,
  promotions=13, quarantine=6 (measured). Schema: cells/promotions/quarantine/cells_fts.
- `bin/writeback_hook_v1.sh` — ACTIVE-by-design, DORMANT-by-wiring: called from crew_dispatch
  DONE branch (usage line + "same gates as promoter v3" in header). Standalone
  `openroot_writeback_promoter_v3.py` NOT FOUND anywhere (find/grep, both trees) → promoter v3
  lives INSIDE the hook's embedded python. Patch: none needed for function; add alias note in
  bin/README so future searches stop chasing the phantom filename. Quarantined duplicate exists
  (state/doc-drafts/quarantine-writeback-20261220T013057Z/) — leave untouched (quarantine-not-delete).

HARVESTER OSCILLATOR (POSC)
- `bin/pod_oscillator_v1.sh` — DORMANT: cycle.count=8, last posc workarea 20261215 (16 days
  stale), STATE=~/openroot/state/pod_oscillator. **crontab -l is EMPTY** (measured) — nothing
  schedules anything on this host. 12 PRINCIPLES rotate per cycle; stage 1 = FTS question-storm
  harvest from pods. Patch: one cron line `MODE=dry bash …/pod_oscillator_v1.sh` weekly +
  receipt to WORKLOG; promote to live only after dry diffs reviewed.
- `bin/agape_oscillator_v2.py`, `optiplex_sovereign_oscillator.py` — adjacent oscillators,
  DORMANT, single-purpose (coordination-layer variants).

CAPABILITY / GAUNTLET / AUTONOMY
- `capability_pass_v1.sh`, `pod_gauntlet_v1.sh`, `hub_autonomy_v1/v2.sh` — all MODE=dry default
  (verified headers), DORMANT (no live processes; pgrep clean). Patch: gauntlet consumes
  task_queue backlog as its exam set; autonomy v2 gated behind two consecutive green gauntlets.

SEAL / VERIFY
- `~/openroot-vault/bin/seal_session_v1.py` — ACTIVE (used throughout; interface: window
  payload_dir_or_file [note]; REFUSED-on-dupe idempotency; record_digest=blake2b-256 canon;
  head=blake2b(prev_head+record_digest)). Chain: 100 rows INTACT at pulse, payloads_verified=0
  field noted.
- `verify_sessions_v1.py` — ACTIVE (--check-payloads flag exists).
- `bin/verify_pathway_chain_v2.py` EXISTS (Phase 0 GAP resolved — earlier find had an -o
  precedence bug) + `verify_pathway_chain.py` (v1), `sync_pathway_chain.sh`,
  `recompute_pathway_attest.py`, `pathway_cache_v1.py`, `feed_sealed_pathways.py`. Pulse reports
  pathway VERIFY_RESULT=PASS → ACTIVE.

MISTAKE ENGINE
- `bin/mistake_engine_v1.py` (+ `mistake_engine_v2.py`; `.retired` sibling kept) — ACTIVE:
  data/mistakes.db 394 mistakes / 69 solutions / solution_fts 69 (parity with synergy_status).
  Docstring: sha256(shape)-keyed solution cache; recurrence = instant non-recompute restore.
  Guard invariant: compost.db is a 0-byte DECOY (AGENTS.md #4) — never point tools at it.

## The synergy loop (explicit, as wired today + minimal patches to close gaps)

question → FTS5 dossier (bm25_dossier over hub+golden pods; ms-scale, 0 J inference)
  → lookup hit? → direct answer WITH (pod_path, locator) citations → writeback_hook grades it
    into graded_answers_v3 (promotions/quarantine gates) → seal_session banks the receipt
  → synthesis miss? → inject dossier into LOCAL ABLITERATED SEAT (corpus-only; context first,
    question second; must abstain on uncovered facts; tag grounding=corpus + podpaths)
  → LOW CONFIDENCE / abstain / fact absent → escalate SAME dossier to planner model via
    OpenRouter (Phase-5 routing winner per role) → graded answer → writeback → pod grows
  → every N cycles: pod_oscillator re-scores coverage (kw_golden recall), mistake_engine logs
    any method error, gauntlet exams the queue, seal closes the chain.
Every turn terminates in EITHER a sealed receipt OR an explicit FAIL-OPEN directive:
  "fact not in corpus → build cheater pod on <topic>" (cheater-pod registry seeded from
  Phase 0/3/4 GAP lists).

## Status roll-up
ACTIVE: hub, golden/derived pods, mistake engine, vault chain, pathway chain, task queue(history),
writeback pods, two llama seats, ollama.
DORMANT (patchable in one line each): oscillator, gauntlet, capability, autonomy, flood_harvest,
crew_dispatch ports, warm_keep.
SINGLE-PURPOSE/MISPLACED: fts_dossier_v2 + fts_bot v1–3 (move to bin), bm25 dossier trio (wire
into dispatch FTS-first TODO).
BLOCKERS needing operator decision: roster pin reconciliation (abliterated vs pinned file);
port strategy for crew (8010 revive vs 8085/39091 adopt); empty crontab (schedule POSC).
