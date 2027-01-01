# GROUNDING_REPORT — Phase 0 (OpenRoot Full-Stack Convergence Plan)

Generated: 2026-12-31 ~18:4x UTC · Host: optiplex3060 · Workspace: ~/github/openroot (canonical, main @ 6c97b7e after ff-pull; tree clean)
All figures basis=measured (printed by live commands this session) unless labeled model-prior/GAP.

## 1. Chain state (bin/pulse.sh, exit 0)

- vault chain: rows=100, status=INTACT, head=2d41a72ba79a936e…(sessions.jsonl tail matches), payloads_verified=0
- retrieval FTS: knowledge.pod.sqlite3 → 3,963 hits in 42,274 ms (searchable, slow-but-working)
- pathway chain: VERIFY_RESULT=PASS
- git: main clean at pull-time 4c95c35 → ff-pulled to 6c97b7e (this session's earlier seals: falsification bank + S2 retraction-lifted commits arrived via origin/main)
- canonical vs legacy: ~/github/openroot and ~/openroot both carry identical bin/ toolsets; ~/openroot remains secondary per brief.

## 2. Repo inventory (gh api users/jesseray718/repos --paginate)

49 repos total. Default branches: 44 main, 4 master (LXMF, Reticulum, RNode_Firmware, markor), 1 develop (firmware). Most-recent activity anchors:
- openroot main 2026-12-31T23:22Z (this session's pushes)
- openroot-product main 2026-12-31T23:23Z (merge 2fd07e0 carrying F-B/F-C fixes + test repairs; remote default branch verified as main, chore branch also pushed)
- black-locust-rmh 2026-12-27, openroot-aerocement-evidence 2026-12-27, une 2026-12-27, aerocement 2026-12-19, agapenet 2026-12-20, wisdom-scaffold 2026-12-20, openroot-dossier 2026-12-23
- Dormant-looking (last push ≤2026-09): civilization2.0, open-cell-thermal-open-cell-the, MeshCore, axiom-library, oscillation-mesh, etaleledger-adjacent set, tinyGS, skills-introduction-to-github, .github
Full list captured in session transcript; nothing deleted/renamed detected vs brief expectations (openroot-private NOT in public enumeration — consistent with private name or absence; GAP flagged: `private repos not enumerated by this API call pattern`).

## 3. Model crew / seats (constraint #2 honored: urllib health checks, body inspected for warmup marker)

- BRIEF SAYS abliterated seat on :8010. REALITY [measured]: :8010 connection-refused; NO llama-server bound there.
- LIVE seats: 127.0.0.1:8085 and 127.0.0.1:39091, both HTTP 200 {"status":"ok"}, NO "Loading model" warmup body, both serving id `Huihui-Qwen3.5-9B-abliterated-Q4_K_M` (via /v1/models).
- GGUF files: ~/models-crew/Qwen_Qwen3.5-9B-Q4_K_M.gguf (6,169,341,984 B, NON-abliterated filename) + HF cache models--Abiray--Huihui-Qwen3.5-9B-abliterated-GGUF (6.1 GB, snapshot contains Huihui-Qwen3.5-9B-abliterated-Q4_K_M.gguf + mmproj-f16.gguf).
- roster.json: NOT FOUND in ~/models-crew, ~/github/openroot/bin, ~/openroot/bin (find returned nothing). Pin authority UNKNOWN → GAP → cheater pod: `roster-json-seats`. The two running seats are likely spawned by crew_launch/crew_warm_keep scripts (both exist in bin/) but their configured port is stale vs the brief's 8010.
- ~/models-crew/.quarantine/quarantine_20261219T003806Z.sha256 exists (quarantine receipt, contents not opened).
- Binary availability: /usr/local/bin/llama-server + ~/llama.cpp/build/bin/llama-server present; pgrep shows 6 llama-family procs (two HTTP listeners confirmed above).

VERDICT for Phase 1 wiring: crew layer is ACTIVE-but-MISLABELED — working abliterated seats exist, but on 8085/39091 without a discoverable roster pin. Smallest activation patch: fix port expectation in whatever dispatch config references 8010, or start the designated seat on 8010 from the cached abliterated GGUF. Do not restart healthy seats blind.

## 4. Pod inventory (walk of *.pod.sqlite3, ro+immutable=1, sidecars skipped)

- Files found: 404 · openable: 402 (2 errors) · WITH FTS5 tables: 372 · total cells across FTS tables: 246,739 [measured]
- Largest single pods: ~/pods/cheatsheets-20261128-045116.pod.sqlite3 (cell_fts, 32,422), cheatsheets-20261127-211206 (32,170), cheatsheets-20261127-211739 (24,027), ~/openroot/pods/cells.pod.sqlite3 (cell_fts, 17,284)
- Golden pods (~/openroot/pods/golden/, -v2 family Dec 7 + v1 family Dec 13–28): algorithm/answers/blake2b/cached/canonical/evidence/file/fts5-v2 all expose cells+words FTS5 internals; agape-v1, black-locust-v1, closure-loop-v1/v2, concepts-synergetic-v1, financial_labor_valuation_bridge are small v1 packs.
- kw_golden-style schema FOUND: golden_sealed_precompiled_packets.sqlite3 table `golden_sealed_precompiled_packets` (22 rows) cols = keyword, filepath, parent, chunk_offset, bm25, mtime, sha256, cell_count, density_score, text + cells_fts shadow tables. This is the keyword-cluster schema the brief anticipates. No table literally named kw_golden* anywhere in the walk → GAP naming mismatch → cheater pod: `kw_golden_schema_index`.
- Writeback promoter target dir: ~/pods/writeback EXISTS but EMPTY (0 files) → promoter is DORMANT-by-absence-of-work, not broken-by-error. openroot_writeback_promoter_v3.py itself NOT FOUND in either bin tree (only writeback_hook variants pending Phase 1 confirmation) → GAP → cheater pod: `writeback_promoter_v3_location`.

## 5. Delta: pod content vs repo content (probe = FTS MATCH counts, measured)

| probe term | cells.pod | work-records pod.db | golden agape-v1 | verdict |
|---|---|---|---|---|
| falsification_thermal_v1 | 0 | 0 | 0 | TODAY'S BANK NOT INDEXED ANYWHERE |
| FRONTV2WATER | 0 | 0 | 0 | frontier reconstruction not indexed |
| agape_cascade_v2 | 3 | 0 | 0 | partial historical coverage in cells.pod |
| cheatsheets | 6 | 2 | 0 | self-referential only |

Reading: the retrieval layer cannot answer questions about this session's sealed work. Every artifact produced since the last pod build (falsification protocol v1, system claim v2, S2 results/receipts, frontier reconstruction, F2 gate) is repo-only. Phase 1 must wire a harvest pass over data/falsification_thermal_v1/ into cells.pod or a dedicated claim pod, else the synergy loop's "answered pod grows" leg never fires for current claims.

## 6. Seal/verify/mistake tooling census (bin/, both trees)

Present: seal_session_v1.py, verify_sessions_v1.py (~/openroot-vault/bin), verify_pathway_chain.py + sync_pathway_chain.sh + recompute_pathway_attest.py + pathway_cache_v1.py + feed_sealed_pathways.py (github/openroot/bin — NOTE: brief names verify_pathway_chain_v2.py; only unversioned verify_pathway_chain.py found → version-drift flag), mistake_engine_v1.py (+ .retired sibling + mistake_engine_v2.py), capability_pass_v1.sh, pod_gauntlet_v1.sh, hub_autonomy_v1/v2.sh, task_queue_v1.py, pod_oscillator_v1.sh, crew_dispatch_v1.sh, crew_warm_keep_v1.sh, crew_launch_v1.sh, crew_fetch_v1.sh, crew_intake_receipts_v1.sh, model_roster_v1.sh, flood_harvest_v1.sh + flood_harvest_v2.py, fts5_bm25_dossier.py + _v2.py, fts5_stopword_dossier_seal.py, autodossier_sealed_cycle_v1/v6.sh, bench_llm_sealed.py, openroot_verify_push.sh, lb_commit_seal_v2.sh, fuse_router_lb_seal_v1.sh, optiplex_sovereign_oscillator.py, agape_oscillator_v2.py, openroot_capability_stack_v1.sh, close_chain_verify_v1.sh.
NOT FOUND by name in this walk: fts_dossier_v2.py, fts_bot_v*, openroot_writeback_promoter_v3.py, writeback_hook_v1.sh, verify_pathway_chain_v2.py → five GAP lines for Phase 1 classification (may exist under other roots/names; Phase 1 does the exhaustive locate-or-build decision).
Mistake DB: brief says ~/openroot/data/mistakes.db behind a header guard; pipeline AGENTS.md invariant confirms compost.db is a 0-byte decoy. Path existence check deferred to Phase 1 wiring (not probed here to avoid touching guarded stores outside read-only intent).

## 7. Standing constraints acknowledged (banked rules carried forward)

- urllib-only for model HTTP (used throughout this report; zero curl POSTs)
- warmup detection via response-body "Loading model" inspection
- blake2b-256 canonical-JSON hashing pinned (PR #181); ship scripts begin git checkout main && reset --hard origin/main; squash-merge via gh pr merge --squash --admin --delete-branch; payload never in git
- vault sealing via seal_session_v1.py + verify_sessions_v1.py, head=[0-9a-f]+ capture, REFUSED:idempotency expected
- basis=measured vs model-prior never blurred; F2_GATE_protocol.md governs MODEL-PRIOR→MEASURED promotion
- commit scope: ONLY user-authorized sets; everything below stays UNCOMMITTED pending one-word approval

## 8. GAP register (cheater-pod directives raised by Phase 0)

1. roster-json-seats — pin file for :8010 (and the real 8085/39091 seats) missing; dispatch config unverifiable
2. kw_golden_schema_index — keyword-cluster schema lives in golden_sealed_precompiled_packets, not a literal kw_golden table
3. writeback_promoter_v3_location — promoter script absent from both bin trees; writeback dir empty
4. fts_dossier_v2 / fts_bot_v* / writeback_hook_v1 / verify_pathway_chain_v2 — named-in-brief components not located by name
5. session-bank-harvest — this session's falsification bank (5 receipts + 3 docs + raw stdouts) indexed in zero pods
6. private-repo-enumeration — openroot-private not visible to public API listing; needs auth-scope confirmation

STOP HERE per output contract: GROUNDING_REPORT printed for review before Phase 1 begins.
