# The H-003 Recompute Challenge

You do not need hardware, a lab, or even to trust us. You need arithmetic and honesty.

All H-003 energy figures are **derived from theoretical modeling, not measurement**.
The derivation is laid out so an independent reader can recompute every number from
first principles and tell us where we are wrong. That is the point of this document.

## The resolved labeling error (worked example)

An apparent contradiction — 12.91 kWh/m2/night capture vs 5.2 kWh/m2/day average
insolation — was investigated and RESOLVED on 2026-12-14 (see docs/CREDIBILITY_NOTES.md):

- 12.91 kWh/night is a **Mode B (RMH fuel-fired)** number: black-locust rocket mass
  heater input, roughly 3.5 kg wood/night equivalent. It is not solar capture and was
  never comparable to insolation.
- Correct area basis: 12.91 kWh/night per **10 m2 array** = 1.29 kWh/m2/night
  (Breathing Cascade Spec v1.1, rule 7).
- Solar Mode A honest budget (fixed-solver v0.2, 5 m2): 4.80 kW incident ->
  1.23 kW carried by air (74% duct-wall loss at honest insulation), ~1.78 kWh/day hot +
  ~2.9 kWh/day cold banked = ~0.94 kWh/m2/day vs 5.2 incident — ratio ~0.18 < 1.0,
  exactly as spec rule 3 requires.
- eta_raw denominator is pinned (spec rule 8): banked hot kWh / 24h incident kWh.

## Your challenge

Recompute the Mode A balance yourself from the inputs above. Deliverables, either one:

1. **A corrected number.** Where does our arithmetic or our loss term go wrong?
2. **The first assumption you would attack.** Panel area basis? Absorptivity (98%
   coating absorptivity vs 40-60% retention — spec rule 6)? The 74% duct loss?
   Night-length boundary?

Open a PR editing this file with your derivation under a `## Derivation by <you>`
heading, or an issue showing your work. Negative results and disagreements welcome —
the claims ledger distinguishes measured / sim / design_claim, and a seal proves a
record has not changed, not that it is true. Truth is exactly what you are invited
to check.

## Source of truth

- Spec: docs/Breathing_Cascade_Spec_v1.1.md (rules 1-8)
- Evidence chain: sealed vault (see docs/CREDIBILITY_NOTES.md)
- Landing page and whitepaper: README.md -> Deep Reading
