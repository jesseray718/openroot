# S2 Falsification Pass — Results & Defect Findings

Date: 2026-12-31 · Harness: s2_falsification_harness.py (sha256 59a50a78…1a82f)
Raw stdout: s2_rerun_stdout.txt (sha256 1f5d6d29…e02cb5) · Baseline run: s2_cascade_baseline_stdout.txt (978cf129…6fcca)
Verdict line: 34 checks, 28 pass, 6 FAIL — every failure triaged below. S2 is NOT killed;
it is DEMOTED-TO-SIMULATION with three confirmed code defects (two in the LIVE product copy).

## What PASSED (doctrine survives where tested)

- Cascade sim: cap never broken under ANY parameterization swept (alpha 0.05–5.0,
  cap 0.5–10.0, rfraction 0.0–1.0, topologies incl. zero-bottom-node); no floor ever
  decreases; no negative allocations. Bottom-first lifts min floor to CAP as designed.
- Distribution sim: uplift accounting conserved (sum(alloc)+legacy==pool) on all
  non-degenerate cases; gini strictly drops on baseline and skew cases; dead nodes
  (capacity<0) excluded safely; zero-pool no-op safe; empty-node-set crash-safe.
- Baseline default run reproduces the published table exactly: marginal ratio 37.5x,
  all three policies reach min_floor=1.0, cum_welfare 258.39 each
  (s2_cascade_baseline_artifacts/, sha e1b3a464… / f7f28b3b…).

## CONFIRMED DEFECTS (each reproduced standalone with exact numbers)

F-A [CRITICAL] merit-top flow-through conservation leak — bin/agape_cascade_v2.py
  (sha256 285864fc…c1fc), allocate() lines ~61-67.
  `flown = hi_share * rfraction` is subtracted from hi nodes proportionally, but when
  NO node qualifies as `lo` (floor<0.20), the added-back loop divides by max(len(lo),1)
  while adding to nothing — supply silently vanishes. Measured conservation error grows
  linearly with rfraction: 3.5 @ rf=0.1 (default), 17.5 @ 0.5, 31.5 @ 0.9, vs supply
  ~35/gen. Consequence at rf=1.0: cumulative welfare DROPS to 234.32 from 258.39 —
  the one parameterization where flow-through destroys value instead of moving it.
  Doctrine direction check fails AT rf=1.0 only; defaults (rf=0.10) leak 3.5 units/gen
  unnoticed. FIX REQUIRED before any physical-cluster interpretation of "surplus
  flow-through": energy accounting must close or the mesh-economics claim has a leak.

F-B [CRITICAL] uplift ordering breaks when ANY node is above threshold —
  src/openroot-product/openroot_product/agape_distribution.py (sha256 405b82b4…fa476),
  distribute() deficit sort + break.
  Deficits sorted ASCENDING with `if deficit <= 0 ... break`: the first ABOVE-threshold
  node (negative deficit) terminates the uplift loop immediately, so bottom nodes get
  NOTHING from channel 1. Repro A (the corpus's own test shape: rich 900/poor 10,
  pool 200): poor receives 55.57 via reward+uniform only, uplift_spent=0.0 — while
  tests/test_core.py::test_uplift_lifts_bottom_first asserts poor >= 90.0. The shipped
  test FAILS against the shipped module (pytest absent in this venv; verified by direct
  call). Fix is `continue` instead of `break`, or sort positive deficits first.
  NOTE: lumo handoff (pod.db r32) claims "Tests prove inequality drops + cap holds" —
  that claim is FALSE for this copy as it stands. RETRACTED pending fix.

F-C [HIGH] fairness brake illusory under sparse contributions — same product copy.
  Reward cap `min(raw, 3/n)` is applied to PRE-normalization shares; after renormalizing
  by tc, a single dominant contributor absorbs the whole reward budget. Repro C (one
  node with 1e9 contribution, 9 zeros, pool 1000): top node gets 454.0 = 4.83x uniform
  average, exceeding the documented 3x brake. Docstring promises "caps how much
  contribution rewards can skew outcomes" — not delivered.

F-D [INFO] grok variant (src/openroot-product-grok/…, sha256 2baae2f0…aec7) is a
  different implementation that PASSES both repros: uplift_spent=90.0, poor=120.56
  (Repro A), top ratio 3.46x (Repro C — still slightly over 3x but bounded). The two
  copies have diverged; the product ("LIVE", per r32 handoff) copy carries F-A/F-B/F-C
  class defects the grok copy does not. Decide which lineage is canonical before any
  deployment claim.

F-E [MINOR] agape_cascade_v2.py writes reports to a LITERAL "$HOME/openroot/workareas/"
  path (Path("$HOME/...") never expands env vars) — created a directory named `$HOME`
  in cwd during the baseline run. Cosmetic; artifacts rescued to
  s2_cascade_baseline_artifacts/ and the stray dir removed.

## Verdict vs SYSTEM_CLAIM_V2 decision rule

S2 kill condition was "any parameterization where floor-raising REDUCES aggregate
welfare or breaks the cap". Result: cap NEVER breaks (all sweeps); welfare reduction
occurs ONLY at rf=1.0 merit-top via the F-A leak — i.e., the doctrine direction holds
for the shipped default (rf=0.10) but the implementation leaks supply at EVERY rf>0 and
inverts value at rf=1.0. Per rule: mesh economics stays SIMULATION-ONLY, now additionally
marked DEFECTIVE-PENDING-FIX (F-A, F-B). No physical multi-cluster evidence exists or
is implied. The agape_distribution "LIVE" status claim requires F-B fix + passing the
corpus's own test before reuse in grants/docs.

## Repro commands (verbatim, runnable)

See harness file; standalone minimum repros for F-A/F-B/F-C were executed inline this
session and their outputs are quoted above with exact figures (55.57 / 0.0 / 454.0 /
4.83x / 234.32 vs 258.39 / err 3.5→31.5).
