# PHASE 7 — ROADMAP_12WEEK.md

Sequencing with per-bank stop/continue gates. Costs labeled basis: OpenRouter figures from
2026-12-31 measured pricing (MODEL_ROUTING.md); joule figures DO NOT EXIST YET (INF-1 pending —
no RAPL measurement has ever been banked; honest placeholder below).

## Bank 1 — Weeks 1–2: Foundations sealed (Phase 0–2 + wiring)

Deliverables: GROUNDING_REPORT (done, this window), WIRING_MAP (done), SEMANTIC_CHAIN_SPEC_v1
(done, real digests), roster/pin decision (INF-2), blake3-or-fallback decision (INF-4), POSC dry
cron scheduled (INF-3), claims_fts pilot schema landed in ONE shard pod (graded_answers_v3 as
host — 13 cells today, quarantine 6 respected).
Cost estimate: OpenRouter ≤$1 (planner consults only; local seat covers corpus work); joules:
local-seat inference measured post-INF-1, estimated ≤50 kJ/wk at 9B Q4 on this hardware
[MODEL-PRIOR — replace with measured after first RAPL reading].
STOP/CONTINUE GATE: continue iff (a) chain verifies INTACT after new seals, (b) INF-2 pin decision
recorded, (c) zero MODEL-PRIOR→MEASURED promotions happened by accident. Any gate failure → fix
before Bank 2; no parallel start.

## Bank 2 — Weeks 3–4: Validation machine green

Deliverables: sci_validate_v1.sh harness (gated: py_compile/bash -n, MODE=dry default); CV-1..CV-6
executed in mandated order; Arm-B independent transient sim written WITHOUT importing the
reconstructed generator (independence is the point — separate code path, its own constants file);
verdicts banked per F2 vocabulary. Expect: CV-1/CV-2 → SIM-CONSISTENT ceiling (meters absent);
CV-4 extended-range sweep either finds counterexample (→ erratum, doctrine update, stop-and-report)
or strengthens PASS.
Cost: OpenRouter ≤$4 (validate-role deepseek-v4.1-flash retries cheap; sonnet only on gauntlet
flag); joules: harness is pure python ≈ negligible compute J; local seat quoting ≤20 kJ/wk
[PRIOR].
GATE: continue iff all six receipts sealed AND no unreproduced number appears in any Bank-3+ doc.
FAIL route: any CV verdict FAIL → Bank 3 pauses; erratum + physics-doctrine review first.

## Bank 3 — Weeks 5–8: Content stream + ACRE dry run

Deliverables: V1–V5 scripts→storyboards→clips→captions→uploads with QR(chain-head)+claims table
on every video; AK-1 tokenomics memo; AK-2 contract set + offline tests; AK-3 disclaimer drafted;
cheater pods built for the 9 registered GAP topics (acoustics, rainwater, rootzone, flotation,
planters, nozzle-die, co2-mineralization, tire-crumb, pv-eol, digestate, cullet, ewaste-busbars,
gfrp-blade — build order by payoff: co2-mineralization > gfrp-blade > cullet > tire-crumb > rest).
Video toolchain cost TBD → cheater pod video-toolchain-budget BEFORE any spend commitment.
Cost: OpenRouter ≤$12 total (scripting ~$2/video × 5 + reserve); YouTube API keys env-only.
GATE: continue iff ≥3 videos shipped with correct basis labels ON SCREEN (spot-audit), AK-2 tests
green, and zero mint-capable code exists before AK-3 sign-off. FAIL: any uncited performance claim
in a published video → takedown/correct + labeling-process postmortem via mistake engine.

## Bank 4 — Weeks 9–12: Grants + physical F2 panel (if access)

Deliverables: GR-1 search log (real deadlines only), GR-2 two applications filled from banked
receipts exclusively (every number traceable to a sealed receipt sha), GR-3 calendar; IF arm A
chosen and access exists: single-panel rig built per BOM (F2-3/F2-4 gates), first instrumented run
attempts ≥12.7 kW sustained threshold — result either way banks a receipt (PASS promotes F2 to
MEASURED per parent protocol; FAIL demotes and triggers erratum).
Cost: OpenRouter ≤$6 (grant drafting synthesis role + webfetch sonar ≤$2); rig materials ≤$50
survey-only until H approves purchase; joules: rig instrumentation logging ≈ 0 compute J.
GATE (program end): continue-to-operations iff ≥1 receipt exists at basis=measured somewhere in
the thermal chain — that single conversion is the program's proof the method works, regardless of
which physics verdict arrives. Otherwise: iterate Bank 2 harness until a measured anchor exists.

## total_cost_estimate (12-week program)

OpenRouter: ≤$23 cumulative across banks (measured-price-based caps above).
Joules: UNMEASURED until INF-1 lands; prior estimate ≤100 kJ cumulative local-seat inference —
label MODEL-PRIOR, replace with RAPL-measured ledger at first banking opportunity. Never present
the joule line as measured before INF-1.
Human hours: ~6–10 h/week operator attention (pin decisions, approvals, rig labor if Arm A).

## Standing invariants carried through every bank

- urllib-only model HTTP; warmup body inspection; curl POST ban honored.
- Scripts gated (bash -n / py_compile; MODE=dry default; live diffs printed first).
- Hashing pinned blake2b-256 canonical JSON (PR #181); payloads never in git.
- Ship scripts begin git checkout main && reset --hard origin/main; squash-merge only; no
  pushed-history rewrites.
- Vault seal + verify per artifact; REFUSED-dupe = idempotency signal.
- basis=measured vs model-prior never blurred; F2 gate governs promotion.
- Commit scope: only operator-authorized sets; extras flagged uncommitted.
