# Credibility Notes

## Energy figures: resolved labeling error, not a physics contradiction

An apparent contradiction — 12.91 kWh/m^2/night capture vs 5.2 kWh/m^2/day average
insolation — was investigated and RESOLVED on 2026-12-14:

- The 12.91 kWh/night figure is a **Mode B (RMH fuel-fired)** number: black-locust
  rocket-mass-heater input, ~3.5 kg wood/night equivalent. It is not solar capture
  and was never comparable to insolation.
- Correct area basis: 12.91 kWh/night **per 10 m^2 array** = 1.29 kWh/m^2/night
  (Breathing Cascade Spec v1.1, rule 7).
- The solar Mode A honest budget (fixed-solver v0.2, 5 m^2): 4.80 kW incident ->
  1.23 kW carried by air (74% duct loss), ~1.78 kWh/day hot + ~2.9 kWh/day cold
  banked = ~0.94 kWh/m^2/day vs 5.2 incident — ratio ~0.18 < 1.0, exactly as
  spec rule 3 requires.
- History: v1.0 inflated numbers were already refuted by the adversarial review
  (2026-11-03/05) and corrected in spec v1.1. This note closes the two stale
  doc lines that survived that correction (contributions ledger line 171 and the
  README draft badge/target) and pins the eta_raw denominator (spec rule 8).

Standing principle: a hash proves a record has not changed; it cannot prove the
record is true. Basis labels (measured / sim / design_claim) carry that weight.
