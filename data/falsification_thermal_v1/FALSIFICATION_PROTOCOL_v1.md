# Falsification Protocol — Thermal Cascade Triple Claim (v1)

Date: 2026-12-31 · Host: optiplex3060 · Status: PROTOCOL (no physical test performed yet)
Banked at: /home/jesse/openroot/data/falsification_thermal_v1/ (with RERUN_RECEIPT.json)

## Claim under test (greatest falsifiable claim)

A 120 m² passive solar-aerocement cascade delivers 2,197 W useful service from
931 W solar in (decomposed 76.6 W mechanical Stirling + 800.7 W cooling labyrinth +
1,319.9 W heat to water), zero grid power; scaled frontier: 15.8 kW thermal to water
at 83–86 °C air exit, 79.2 kWh/day (5 equiv sun-hours); radiative stagnation ceiling
341 °C at eps=0.10, and NO swept configuration delivers >=264 °C steam.

Sources [SEEN]:
- ingested.sqlite rowid:17 (msgs_fts) — "Verified Numbers" block: 931W→2,197W,
  triple utility split, Passive COP 8,544, "219.7% functional service multiplier —
  NOT >100% efficiency". Path: /home/jesse/deploy_target/openroot/context_bridge/
  quarantine_seal_20261005/cred_leak_20260930_190258/ingested.sqlite
- pod.db rowid:71 (artifact_fts) — frontier v2-WATER "THE NUMBER" (15.8 kW /
  79.2 kWh/day / 120 m² min / 341 °C ceiling) and thermal_balance_v63 sweep result
  (0 configs reach 264 °C steam). Path: ~/.local/state/openroot-work-records/pod.db
- thermal_frontier_v2_water.json top1: n_ch=16, n_p=24, ch_d=30cm, chimney=8m,
  temp_C=83.1, q_water_W=15844, aperture_m2=120, kwh_day_5sun=79.2
  (sha256 fd796fd1…5707a, identical in vendor-cleanup / deploy_target / kai-intake)
- joule_leverage_analyzer.py docstring (fts_index.db r69): corpus's own caveat —
  "All metrics theoretical until physical validation with meters/logs."

Provenance state of every number above: MODEL-PRIOR [INFERRED]. No meter data exists
in the indexed corpus. This protocol is the path from MODEL-PRIOR to MEASURED.

## Sub-claims and falsifiers

F1 — TRIPLE-UTILITY DECOMPOSITION
  Claim: 931 W solar in → 76.6 W mech + 800.7 W cooling + 1,319.9 W heat out;
         total useful = 2,197 W (2.36× solar input via ambient harvest).
  Instrumentation:
    - Solar input: calibrated pyranometer at panel plane + anemometer (air-side
      enthalpy check), logged 1 Hz.
    - Water side: inline flow meter + matched PT-100 pairs in/out of Hot Tank A
      coil → Q_heat = ṁ·cp·ΔT.
    - Air/cooling side: dry-bulb+wet-bulb at labyrinth inlet and outlet →
      Q_cool from Δ(h)·ṁ_air.
    - Mechanical: Stirling shaft torque×rpm (dyno brake or Prony brake + load cell)
      OR generator output × measured electrical efficiency.
  Falsified if: steady-state (≥30 min, insolation ±5%) sum of measured outputs
  disagrees with the 931 W input ledger by >15%, or any single channel misses its
  claimed value by >25%, or measured useful/solar ratio <1.5 while claim says 2.36.
  NOTE: claim survives only as ENERGY fraction WITH ambient harvest counted;
  any exergy-based publication must relabel (see ISSUES in session record).

F2 — FRONTIER SCALE (15.8 kW thermal @ 83–86 °C, 120 m²)
  Claim: v2-water top1 config reproduces 15,844 W to water at 83.1 °C air exit,
  79.2 kWh/day at 5 equivalent sun-hours.
  Instrumentation: build-or-simulate-to-scale per top1 geometry (16 channels,
  24 panels 5×1 m, 30 cm channel dia, 8 m chimney); same water-side calorimetry
  as F1 plus air-exit thermocouple array (≥5 points across 83–86 °C band).
  Capacity basis must be stated: 5 equiv sun-hours is an ASSUMPTION
  (region_basis "SE Missouri ~4.5–5", per thermal_frontier_v1.json note).
  Falsified if: sustained q_water <12.7 kW (−20%) under ≥800 W/m² plane flux, or
  air exit outside 83–86 °C at rated flux, or daily integral off by >20%.

F3 — STEAM EXCLUSION + CEILING (the hard negative half)
  Claim: (a) 0 configurations in the audited sweep deliver ≥264 °C steam
  (re-verified deterministically 2026-12-31: thermal_balance_v63.py sha256
  3cdd17ac…3335, 2 runs, both "Found 0 configs meeting targets", stdout sha
  c0f1fe34…42dd3, normalized-output determinism check passed);
  (b) radiative stagnation ceiling 341 °C at eps=0.10 selectivity.
  Instrumentation: stagnation test on the highest-performing swept geometry —
  seal flow, measure absorber plate temperature vs time to steady state under
  peak flux; independently verify coating emissivity (eps meter or integrating-
  sphere reflectance at 8–14 µm).
  Falsified if: steady-state plate temperature exceeds 341 °C + measurement
  uncertainty (>±5 K) → ceiling wrong; OR any physical build delivers measurable
  steam ≥264 °C saturation → sweep exclusion wrong (and the 4.9 MPa hazard line
  in v63 output becomes live: pressure-vessel protocols mandatory before ANY
  such test).

## Decision rule

- All three pass → claim promoted MODEL-PRIOR → MEASURED; SARE/grant docs may
  cite meter receipts.
- F1 or F2 fails → claim demoted; the failing channel gets a public erratum entry
  (append-only, hash-sealed per standing convention).
- F3 fails in EITHER direction → physics doctrine update required before any
  further cascade design work; stop-and-report gate.

## Known gaps before testing (do not skip)

1. v2-water frontier GENERATOR SOURCE IS LOST: no .py/.sh producing
   FRONTV2WATER/q_water_W exists in vendor-cleanup, kai-intake, deploy_target,
   sdcard-sync, or corpus tidbits bin trees (grep, 2026-12-31). The JSON is
   banked-only; F2 requires reconstructing the generator from thermal_balance_v63.py
   physics (FIX1–FIX4) and reconciling against the banked top1 row BEFORE any
   physical test. Until reconciled, 15.8 kW is UNREPRODUCIBLE-IN-SOURCE, not just unmeasured.
2. Joule-leverage analyzer assumes human_watts 80–300 W and system_kwh=0 for
   passive sets — F1 ledger must not inherit these defaults for the cascade node.
3. 21-day wet cure (Kai prompt hard constraint #1) gates any aerocement build.
