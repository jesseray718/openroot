# PHASE 6 — PLAN_BOARD.md (master task roster)

Columns: TaskID | Class | Owner | Seat | Input | Output | Acceptance gate | Budget/time | Priority
Verdict vocabulary for validation tasks: PASS / FAIL / SIM-CONSISTENT / MODEL-PRIOR-OPEN.
Seats: L = local abliterated seat (corpus-only, $0) · P = planner (Phase-5 routing winner) ·
F = FTS5 retrieval leg ($0, 0J) · H = human/operator.

## Stream 0 — prerequisites (blockers surfaced by wiring, need operator word)

| ID | Class | Owner | Seat | Input | Output | Gate | Budget | Pri |
|---|---|---|---|---|---|---|---|---|
| INF-1 | metering | Hermes | F | questions-100 item 9 (RAPL collector command unknown-unverified) | working joule ledger source | one rapl read printed basis=measured | 0$/1h | P0 |
| INF-2 | crew config | H+Hermes | — | roster.json pins NON-abliterated Qwen_Qwen3.5-9B-Q4_K_M (sha d784ce9e…, MATCHES disk) vs live seats serving ABLITERATED (sha bb30f918…) | re-pin decision recorded (constraint #1 says abliterated = corpus seat → re-pin proposed) | operator approves pin direction before any volume dispatch | 0$/0.5h | P0 |
| INF-3 | scheduling | H | — | crontab EMPTY; POSC cycle.count=8 idle since 2026-12-15 | weekly MODE=dry cron lines reviewed | dry diffs shown before any MODE=live | 0$/0.5h | P1 |
| INF-4 | deps | Hermes | — | python blake3 module ABSENT (import fails, measured) | venv-installed blake3 OR spec fallback MERKLE-KDF=v1-b2b chosen | SEMANTIC_CHAIN_SPEC §5 decision recorded | 0$/0.5h | P1 |

## Stream 1 — claim validation (sci_validate_v1.sh harness: deterministic numeric re-derivation + independent transient sim [MUST NOT import reconstructed generator] + claimed-uncertainty bound; planner "validate" role attacks arithmetic adversarially; local seat quotes provenance only)

| ID | Target claim (in mandated order) | Current receipt state | Tool path | Verdict ceiling w/o meters | Pri |
|---|---|---|---|---|---|
| CV-1 | F2 q_water 15.84 kW @ 83.1 °C | source-reproducible (frontier reconcile 10/10, sha e7e64385…) | Arm-B independent transient sim | SIM-CONSISTENT max | P0 |
| CV-2 | 79.2 kWh/day @ 5 sun-hours | same JSON row kwh_day_5sun=79.2 | Arm-B daily integral ±20% band | SIM-CONSISTENT max | P0 |
| CV-3 | 341 °C radiative ceiling (eps=0.10) | handoff prose only (pod.db r71); NO harness rerun | stagnation-physics re-derivation script | PASS-as-arithmetic / MODEL-PRIOR-OPEN physically | P1 |
| CV-4 | 0 configs ≥264 °C steam | RERUN GREEN twice, deterministic (receipt c0f1fe34…, exit=1 "Found 0") | re-execute v63 grid + boundary stress (chimney↑, aperture↑) to find ANY counterexample config | PASS(sim-range) — extend range until counterexample or exhaustion proof | P1 |
| CV-5 | mesh-economics welfare cap / no-floor-decrement | S2 harness 34/34 green POST-fix (receipt 0e33af99…); pre-fix leaks F-A documented red | adversarial sweeps extended (tier-count variation, rf∈[0,1] fine grid) | PASS(sim) | P1 |
| CV-6 | fairness ratio 2.18× (post-fix brake) | repro verified ≤3× (S2_GREEN_RECEIPT) | property test: random contribution vectors, assert max/avg ≤ 3+ε always | PASS(prop-test) | P2 |

Harness output format: one JSON receipt per target {claim, method, inputs_sha, result, verdict,
basis} → sealed; FAIL routes to erratum + stop-and-report gate per F2 protocol.

## Stream 2 — F2 physical gate

| ID | Task | Input | Gate | Budget | Pri |
|---|---|---|---|---|---|
| F2-1 | commit pending F2_GATE_protocol.md — DONE this window (commit e6745d5c, pushed) | — | sealed | — | done |
| F2-2 | choose arm A (single-panel rig) vs arm B (independent transient sim); A preferred iff site/lab access exists — operator call | F2_GATE_protocol.md §Two arms | decision recorded in WORK_LOG | 0$/0.5h | P0 |
| F2-3 | single-panel rig BOM from pod specs (ingested r17 geometry + v63 FIX1 pitch rule + registry gel ratios) | pods + library materials | BOM priced at Missouri rates, procurement list signed | <$50 survey | P1 |
| F2-4 | sensor/procurement gate: pyranometer, flow meter, matched PT-100s, ≥5 TCs, dyno/brake or generator+meter | vendor quotes | quote sheet banked; nothing purchased without H approval | 0$ | P1 |

## Stream 3 — content/video (script → storyboard → clips → caption → upload; QR to chain head + claims table on EVERY video; ranking = humanity-payoff × corpus-readiness)

| Rank | Topic (from 19-item inventory) | Why ranked | Readiness caveat carried ON SCREEN |
|---|---|---|---|
| V1 | A1 buried labyrinth cooling | highest humanitarian payoff (cooling without electricity); specs cited (r17, breathing-cascade spec v1.1) | 35°F-at-100°F figure = MODEL-PRIOR; show basis label |
| V2 | A5 evaporative-cooling media | cites content_graph r9/r11 (18 °C passive claim, water math) | same labeling discipline |
| V3 | C2/C5 ferrocement dome + hull | complete BOM lineage ($18.5k dome, hog-ring 4–8× labor) | structural values "engineer review required" IN-SOURCE |
| V4 | B2 thermal-mass tank wall | bridges to the 15.8 kW frontier story | frontier numbers REPRODUCIBLE-not-measured |
| V5 | A3 volumetric absorber panel | boldest visual (blackbody concrete) | MUST carry F-gates-open banner; no performance claims without receipts |

Pipeline budget: scripting via router (synthesis role $≤2/video est.), clips generation cost TBD
by tool choice (GAP → cheater pod: video-toolchain-budget), upload automation GAP (YouTube API
key handling — never in git, env only).

## Stream 4 — ACRE token + smart contracts

| ID | Task | Gate | Pri |
|---|---|---|---|
| AK-1 | tokenomics memo: work-equivalent credit; printed blackbody panel = N units; joule backing ONLY from popw RAPL receipts (depends INF-1); chain-anchored issuance refs | no number without measured-J source; design_claim labels everywhere | P1 |
| AK-2 | Solidity set: ERC-20 + reward-minter + OTS-proof-verifier + hardhat/foundry tests | tests green offline; dry audit passed | P2 |
| AK-3 | no-financial-advice doc + deployment gate | legal-style disclaimer reviewed by H BEFORE any mainnet touch | P2 (hard gate) |

Standing rule inherited from S3 falsification: any mint without matching metered-joules receipt
is itself a falsifier event — halt language, not just code.

## Stream 5 — grants

| ID | Task | Rule | Pri |
|---|---|---|---|
| GR-1 | aligned-grant search (rural energy infra, climate adaptation, materials non-profit lanes) | every candidate logged w/ deadline + fit score; NOTHING invented — searches only | P1 |
| GR-2 | template fill from corpus evidence w/ basis labels | HARD RULE: never cite MODEL-PRIOR as measured; SARE v0.2 framing precedent (r71) shows COP-boundary language works | P1 |
| GR-3 | dead-line scan (NSF SBIR Nov-2026 close passed per r32) | next-cycle calendar built from GR-1 results | P2 |

## Every stream ends in: sealed receipt + WORK_LOG line (~/openroot/state/heart/WORKLOG.md convention).
