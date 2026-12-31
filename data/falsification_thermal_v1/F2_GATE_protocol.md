# F2 Gate — Instrumented Build-or-Sim-to-Scale Protocol (v1)

Date: 2026-12-31 · Status: GATE DOCUMENT (awaiting operator authorization to execute)
Parent: FALSIFICATION_PROTOCOL_v1.md §F2 · Prerequisite closed: frontier numbers are
REPRODUCIBLE-IN-SOURCE (FRONTIER_RECONSTRUCTION_RECEIPT.json, commit d07be206) but
remain MODEL-PRIOR until this gate runs.

## Claim under test (F2, verbatim from parent protocol)

The v2-water top1 config reproduces ~15.8 kW thermal to water at 83–86 °C air exit,
79.2 kWh/day at 5 equivalent sun-hours, on 120 m² aperture:
  n_ch=16 parallel spirals, n_p=24 panels (5 m × 1 m), ch_d=30 cm, chimney=8 m,
  flow≈0.636 kg/s, temp≈83.1 °C, q_water_W=15844, kwh_day_5sun=79.2.

## Two arms (operator picks one; ARM A preferred if any lab access exists)

ARM A — PHYSICAL BUILD-TO-SCALE (or single-panel rig scaled by similarity):
  Build the top1 geometry at 1:1 panel section (one 5×1 m glazed absorber panel with
  16-channel spiral manifold, 30 cm channel dia, pitch 31 cm per FIX1 rule) plus an
  8 m stack column; extrapolate n_p=24 via measured per-panel ΔT × flow, NOT by
  building 24 panels. Full 120 m² build only after single-panel pass.

ARM B — SIM-TO-SCALE VALIDATION (software-only gate):
  Re-implement the cascade as a transient model (independent code path, NOT importing
  the reconstructed generator) driven by real insolation/ambient time series for the
  claimed site basis (SE Missouri, ~4.5–5 equiv sun-hours per thermal_frontier_v1.json
  region_basis note); compare daily integrals against the 79.2 kWh/day figure and the
  steady-state point against 15,844 W @ 83.1 °C. Arm B upgrades confidence but cannot
  falsify sensor-level errors — it tests arithmetic coherence, not physics. Mark any
  Arm-B-only pass as SIM-CONSISTENT, never MEASURED.

## Instrumentation (both arms)

  - Solar input: calibrated pyranometer at panel plane, 1 Hz logging (acceptance
    requires ≥800 W/m² plane flux windows for rated-output claims).
  - Water side: inline flow meter + matched PT-100 pair in/out of load coil →
    Q = ṁ·cp·ΔT logged continuously; cp stated per medium (1005 J/kg·K air-side per
    generator reconstruction; 4186 J/kg·K if water-side calorimetry used).
  - Air side: ≥5 thermocouples across the claimed 83–86 °C exit band.
  - Stack/chimney: ΔP across stack to verify thermosiphon flow independently of the
    model's friction estimate (resid target ≤1e-3 per solver convention).
  - Capacity basis discipline: every daily figure must state its sun-hour assumption
    explicitly (5 equiv sun-hours is an ASSUMPTION, inherited from v63 FIX3).

## Acceptance / falsification thresholds (parent protocol, unchanged)

  PASS  : sustained q_water ≥ 12.7 kW (−20% floor) under ≥800 W/m² plane flux, AND
          air exit within 83–86 °C at rated flux, AND daily integral within ±20% of
          79.2 kWh at stated capacity basis.
  FAIL  : any threshold missed → F2 demoted, append-only erratum entry per standing
          convention; frozen/sealed files stay byte-identical.
  INDETERMINATE : weather-blocked runs re-schedule; never silently drop bad days.

## Data schema for receipts (bank under this dir when executed)

  f2_run_<utc>.json: {arm, config(top1 fields verbatim), instrument_serials[],
  raw_stream_path, sha256(raw_stream), derived_daily_kwh, capacity_basis_C,
  verdict(PASS|FAIL|INDETERMINATE), harness_version}
  All receipts hash-chained into the bank ledger on commit (seal pattern).

## Execution prerequisites (current state)

  [x] Source-level reproducibility (generator reconstructed, reconciled 10/10)
  [ ] Operator authorization for arm selection and site/lab access
  [ ] Independent transient model written for Arm B (must NOT import the
      reconstructed generator — independence is the point)
  [ ] Instrument procurement list signed off (Arm A)
  [ ] 21-day wet cure constraint acknowledged for any aerocement element (Kai
      prompt hard constraint #1) — does not block metal/glass single-panel rig

## Decision rule

  Arm A PASS → F2 promoted MODEL-PRIOR → MEASURED at single-panel scale; 120 m²
  extrapolation then becomes a NEW claim requiring its own receipt.
  Arm B PASS → status SIM-CONSISTENT; physical claim remains open.
  Either FAIL → stop-and-report gate per parent protocol; no grant/SARE language
  citing 15.8 kW may proceed while F2 is failed or indeterminate.
