# CORRECTIONS — Serial-loop recheck: Carnot-remainder language audit (S-4)

Append-only companion to SERIAL_LOOP_RECHECK_v1.md (chain row 116 family). Sealed
documents are NEVER edited; every conversion below is a DRAFT ENTRY for future
documents or for sealing alongside this row. Audit machine output:
S4_LANGUAGEAUDIT_receipt.json (sha256 2b796350…, blake2b canonical 2b79635014446568…).

Operator directive (governing): "Carnot 30% does not mean 70% loss; it means rejection
by that component, and the heat/cold remains captured and stored."

## STANDING RULE C-1 (proposed, for adoption into SEMANTIC_CHAIN_SPEC / doc gates)

> Any future document expressing an efficiency figure MUST state where the complement
> goes. An efficiency figure without a complement-disposition line is MALFORMED.
> Form: "<N>% efficient; the complementary <100−N>% is rejected at temperature T to
> <disposition: storage / labyrinth / regen bed / sky / sink X>, counted as <product class>."

## ADJUDICATED HITS (from the 61-file sweep; P1=discard-framing 8, P2=no-disposition 40)

### TRUE conversion candidates (efficiency/rejection framed as loss, no disposition):

1. docs/Breathing_Cascade_Spec_v1.1.md:77 — "Carnot 14–19%, practical Stirling 7–11%
   of through-flux (review §7, Table 4)."
   CONVERTED STREAM LANGUAGE: "Stirling converts 7–11% of through-flux to shaft work;
   the complementary 89–93% is rejected across the engine temperature span — the
   high-grade fraction exits with the hot exhaust to the regeneration/storage train,
   the low-grade fraction to the condenser sink. Rejection is ROUTED, counted, and
   reusable; it is not discarded. Where each fraction lands in THIS spec: see §7
   routing table (exhaust→storage charge; condenser→labyrinth preheat loop)."

2. docs/Breathing_Cascade_Spec_v1.1.md:172 — "30 bar needs 233 °C … Carnot ceiling
   ~14–29%."
   CONVERTED: "The 14–29% Carnot ceiling bounds the WORK fraction extractable between
   233 °C and sink; the balance is rejection heat at component temperatures, routed to
   storage/labyrinth per the cascade doctrine (COGEN_ACCOUNTING_v1 §A stream diagram).
   Ceiling statements must name the sink temperature AND the complement disposition."

3. docs/SYSTEM_CLAIM_V2_mesh_buildlist.md:21 — "Stirling eta <= Carnot = 1 - Tc/Th.
   Realistic 40-60% of Carnot..."
   CONVERTED: append disposition clause: "...of Carnot; the remaining 40–60% of the
   Carnot allowance is rejected heat carried at engine-span temperatures into the
   regeneration/storage train — utilization accounting (93%-class claims) exists
   BECAUSE this rejection is captured, not because losses vanished."

4. docs/SYSTEM_CLAIM_V2_mesh_buildlist.md:23 — "Passive COP 8,544 | Solar efficiency
   93.1%" claims vs public whitepaper divergence.
   NOTE (not a language fix, an integrity flag): both figures lack disposition lines
   AND lack provenance pins; they remain quarantined pending CV-suite reconciliation.
   Rule C-1 would render them malformed on arrival.

5. unified_business_plan.md:125–140 (§14 Architecture A/B, 21% PV / 60% collector /
   93% vs 74%) — PARTIALLY corrected by row-111 CORRECTIONS (coverage framing adopted,
   EIA baseline supersedes 116.8). REMAINING conversion: every percentage there must
   carry its disposition line when §14 is next rewritten; e.g. "PV ≈74%" → "PV delivers
   86.0 kWh/day useful electric; the complementary fraction is (a) unharvested
   irradiance (insolation × area bound), (b) module/conversion losses rejected at
   panel temperature to ambient air, (c) inverter/balance-of-system losses — none of
   which re-enter the thermal streams."

6. docs/CLAIMS_TABLE.md:16 — "~98% absorption ... system efficiency u[nverified]."
   CONVERTED: add disposition for the complementary 2% (reflected/refracted/convected
   at glazing interface → ambient) and mark the system-efficiency slot as needing its
   Rule-C-1 disposition before any claim promotion.

7. README.draft.md:45 — "optimized for energy efficiency and minimal waste."
   ADJUDICATION: marketing prose, not an efficiency figure; Rule C-1 applies to figures.
   Flagged for style pass only, no numeric conversion required.

### FALSE POSITIVES (audit regex over-matched; disposition present in surrounding text):

- COGEN_ACCOUNTING_v1.md coverage lines (:4,:241,:373,:380) — coverage RATIOS against
  demand caps, with dispositions printed in §B tables (surplus→drying/aquaponics;
  damper leakage accounted). Compliant.
- DESICCANT_ENERGY_v1.md coverage-collapse lines (:104–148, :200, :215) — same class;
  regen diversion IS the disposition (routed to desiccant beds). Compliant.
- GEOMETRY_OPTIMIZATION_v1.md:224 (Nu acceptance threshold) — not an efficiency figure.
- FALSIFICATION_PROTOCOL_v1.md:17 ("NOT >100% efficiency") — guard language, compliant.
- REPURPOSE_MATRIX.md W3/W9/W10/W11/W13 — industrial/agricultural waste-stream DATA
  describing third-party losses as repurpose FEEDSTOCK; the matrix's whole purpose is
  routing those streams. Contextually compliant with stream doctrine.
- unified_business_plan.md:145/:160 — these ARE the corrected stream-language passages
  ("rejected heat is a resource, not a loss"). Compliance exemplars, keep.

### Hub corpus probes (pod side):
"wasted" → 3 hits, ALL code-snippet artifacts (printf labels), zero efficiency-framing
cells. "heat is lost" → 0. "discarded" → 3 (prompt-contract text, non-applicable).
"goes nowhere" → 0. "Carnot loss" → 0. Corpus pods are clean of discard-framing
efficiency language; the problem lives in derived docs only.

## DISPOSITION OF THIS FILE
Draft entries above become binding only when a future row adopts Rule C-1 or rewrites
the cited sections. No sealed file was touched by this audit (scan-and-list only).
