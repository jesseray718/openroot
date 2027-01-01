# CORRECTIONS — Cascade-vs-PV: coverage framing, provenance of 93%/74%, arithmetic caveats

Date: 2026-12-31 · Append-only companion (no sealed file edited). Mechanism per Gate 10.
Trigger: operator message 2026-12-31 reframing 93% vs 74% as whole-home energy COVERAGE
(not conversion efficiency), demanding provenance check before seal.

## C1 — Framing correction (ADOPTED)

The authoritative framing of the cascade-vs-PV comparison is §14 of
/home/jesse/openroot/data/unified_business_plan.md (dated 2026-12-31): **whole-home
demand coverage on a stated 116.8 kWh/day baseline**, not conversion-path efficiency.
The phrase "high-load-density" — which appeared in a Dec-30 relayed local-seat verdict
(session local-ec9384e4…, llama-cli output audited in chat) and in Hermes chat restatements
("superior only in high-load-density heat applications") — is STRUCK as a concept.
It originated in the relayed model verdict, not in §14 or any corpus spec.

## C2 — Nothing about this was sealed in the chain (premise correction, grep-verified)

"Operator asserted the wrong version is now sealed in the chain." Measured 2026-12-31:
- `high-load-density` / `high load density`: ZERO occurrences in the vault chain
  (~/openroot-vault/chain/sessions.jsonl, 110 rows), ZERO in sealed plan docs
  (workareas/plan-20261231T1845Z/, receipts/plan-convergence-20261231/).
- Chain notes mentioning cascade/photovoltaic comparison: ZERO.
The conversion-framing restatement lived in CHAT session history only (append-only by
nature, never sealed). No chain row requires retraction; this entry is the forward
correction of record for all future citations.

## C3 — Provenance of 93% and 74% (the operator's pre-seal check)

SOURCE: unified_business_plan.md §14 lines 121–141, hand-arithmetic composed in-session
2026-12-31. NOT produced by any script:
- grep thermal_balance_v63.py, thermal_cascade_v2.py, agape_cascade_v2.py for
  0.93/0.74/93%/74%/116.8 → ZERO hits. No generator exists for these percentages.
- HUB probes: "93%" coverage → 0 hits; "74%" PV → 0 hits; "116.8" → 0 hits.
  The numbers are not in any indexed pod; §14 is their only home.

BASIS: DAILY, not annual. 116.8 kWh/day baseline, explicitly stated in §14 line 123:
55 heat + 25 cooling (COP-adjusted) + 8 mechanical + 28.8 electricity. The attribution
"EIA-typical average US household" carries NO fetchable citation anywhere in the corpus
→ NEEDS-CITE before any external use. (For context only, not verified here: EIA publishes
residential averages; matching 116.8 to a specific EIA table year was not done this session.)

INPUT DECOMPOSITION (per §14's own provenance labels):
- SEEN/script-backed: 15.8 kW / 79.2 kWh/day / 83 °C / 120 m² / 5 sun-h — the ONLY
  reproducible input feeding the arithmetic (thermal_frontier_v2_water.json sha fd796fd1…,
  generator reconstructed + reconciled 10/10; handoff pod.db r71). PV 20–40% efficiency
  range: pod_knowledge_fts5.db r32/r145 (SEEN).
- MODEL-PRIOR (no measurement, no script): the 116.8 baseline split; collector 60%;
  AC COP 3.5; sorption COP 0.4; Stirling 5–8% of Carnot; motor/drive/alternator/belt
  efficiencies; Carnot 16.3% @ 83 °C. §14 labels all of these itself.

## C4 — Arithmetic caveats that MUST travel with any citation of 93%/74%

Independent recompute 2026-12-31 (basis=measured arithmetic over the document's own
figures; no new assumptions):

1. ARCHITECTURE B (108.3 kWh/day → 92.7% ≈ 93%) does not close its energy streams.
   It counts the FULL collected 79.4 as delivered heat AND adds sorption cooling 19.9
   (which consumes ~49.75 kWh/day heat input at COP 0.4) AND Stirling mech 4.9 +
   elec 4.1 — all from the same collected stream, with conversion inputs never
   subtracted. 79.4 + 19.9 + 4.9 + 4.1 = 108.3 > what 79.4 collected can deliver.
2. §14.2's corrected table is internally inconsistent at line 178: it labels "~93%"
   as "Cascade direct-heat (no Stirling)" but 79.4/116.8 = 68%. The 93% arithmetic
   requires the Stirling/cooling components; direct-heat-only is ≈68%. Cogeneration
   (4.9+4.1+70.0 = 79.0 → 67.6% ≈ 68%) is arithmetically consistent.
3. ARCHITECTURE A (86.0 → 73.5% ≈ 74%) over-allocates the same way: resistive heat
   27.2 (≈27.8 elec input) + cooling 7.9 (≈2.3 elec) + mech 23.0 (≈27.8 elec) +
   "leftover electricity 27.8" ≈ 58 kWh/day electricity demanded from a 27.8 kWh/day
   generator. The 74% inherits the same structural double-count as the 93%.

Direction survives: heat-dominated whole-home loads favor direct heat delivery over
PV-electric routing — that qualitative claim is sound and is §14's VERDICT. The specific
percentages are not cleanly derived and must never be quoted bare.

## C5 — Sealable corrected statement (the text of record)

"On a stated daily whole-home basis (baseline 116.8 kWh/day — MODEL-PRIOR 'EIA-typical',
NEEDS-CITE), §14 of unified_business_plan.md compares COVERAGE: PV ≈74% (86.0 kWh/day
useful), cascade-as-written ≈93% (108.3 kWh/day). Both figures carry a stream-accounting
double-count (conversion inputs added on top of the same collected stream they are drawn
from); the configuration-split corrected accounting (§14.2, re-verified) gives
direct-heat-only ≈68%, cogeneration ≈68% (79.0 kWh/day), PV ≈74% as-written. The only
script-reproducible input in the comparison is 79.2 kWh/day thermal collection (frontier
v2-water, generator reconstructed and reconciled 10/10). Hybrid (cascade heat + PV
electric) remains the strongest configuration. Falsification threshold banked in §14.2:
an instrumented prototype whose cogeneration coverage on the same 120 m² EXCEEDS ~74%
would falsify the modeled conversion penalties (modeled gap: −6 points, PV leads)."

Configuration split (re-verified arithmetic):
| configuration | useful kWh/day | coverage of 116.8 | consistency |
|---|---|---|---|
| PV as written (§14 A) | 86.0 | ~74% (73.5) | elec over-allocation (C4.3) |
| Cascade direct-heat only | 79.4 | ~68% | clean, but zero mech/elec |
| Cascade cogeneration (§14.2) | 79.0 | ~68% (67.6) | consistent (C4.2) |
| Cascade as written (§14 B) | 108.3 | ~93% (92.7) | double-count (C4.1) — quote ONLY with caveat |

## C6 — Disposition of operator's proposed replacement sentence

Operator proposed sealing: "the cascade covers ~93% of average US home energy needs;
PV covers ~74%." LANDED IN MODIFIED FORM (C5): the bare sentence would place a
double-counted figure in the chain without its caveat, violating basis discipline.
The framing correction (coverage, not conversion) is adopted in full; "high-load-density"
struck in full. If the operator wants the bare 93/74 sentence sealed anyway, it can be
appended as an OPERATOR-ASSERTED row with C4 caveats attached — one word required.

Provenance of this correction entry: §14 text read directly (lines 118–184); arithmetic
recomputed independently this session; grep/hub probes as logged in session transcript.
