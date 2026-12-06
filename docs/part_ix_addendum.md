# Part IX — Proof of Provable Work (PoPW): Joules a Joule

*(Append to WHITEPAPER_v1.4.md as Part IX, after Part VIII Threat Model. Update the title-page revision line to v1.4.1 and add the Appendix C entry below.)*

---

## IX.1 The Problem: Work That Cannot Prove Itself

Bitcoin demonstrated that energy expenditure can anchor trust: burn Joules, get an immutable ledger. Its flaw is that the energy buys nothing but the lottery ticket — the computation is discarded by design. Proof-of-stake replaced energy with capital, trading a physical anchor for a financial one, inheriting the inequalities of the money system it replicates.

Both systems share an unstated premise: that provable work must be *purposeless* work, because purposeful computation resists verification. This paper rejects that premise. Purposeful computation can prove itself — if the proof travels with the result.

OpenRoot's position in one sentence: **energy spent on useful computation should yield proof of exactly that computation, Joule for Joule.** We call this *proof of provable work* (PoPW).

- basis: design_claim — PoPW is a framing of mechanisms this paper has already demonstrated; it is not yet a deployed consensus protocol.

## IX.2 The Mechanism Already Exists Here

Every stage of the OpenRoot pipeline already couples three measured quantities:

1. **Energy**: Intel RAPL counters sampled before and after each pipeline step, recorded as `joules_delta` in the sealed step record. basis: measured — e.g., 4114 J measured over one 90-second thermal-cycle computation.
2. **Work**: the inputs and outputs of the step, hashed canonically (BLAKE3 per cell, BLAKE2b-256 over canonical JSON for dossiers, sha256 for chain links) and sealed into a hash-chained ledger. basis: measured — cross-device zero-recompute verification succeeded on a separate node with no generator contact.
3. **Anchor**: periodic chain-heads timestamped into Bitcoin via OpenTimestamps. basis: measured — 412 tips anchored as of 2026-12-06; verification classifies each anchor Verified or Pending by block inclusion.

The trio is the unit of account we propose as fundamental: a **receipt** that binds (energy_in, work_hash, anchor_time). A PoPW-compatible record is one where an auditor can confirm — without re-executing the computation, and without trusting the operator — that this much energy was spent producing this artifact at this time.

- basis: measured for the three mechanisms; basis: design_claim for their composition into a proposed protocol.

## IX.3 Why Energy Is the Right Denominator

Permaculture principle P02 (Catch and Store Energy) treats energy as the primary wealth of a system. PoPW is the digital translation: computation is a transformation of stored energy into structured information, and the receipt is the conservation law made auditable.

Three consequences follow:

1. **Anti-plagiarism by physics.** A claimed result without a matching energy receipt is suspect; duplicating a receipt is detectable (chain links); inflating energy costs only the counterfeiter. Useful work cannot be faked cheaper than doing it, when the proof includes the doing.
2. **A common unit across unlike systems.** Thermal cycles, retrieval benchmarks, and dossier generation are incomparable in their native units. In Joules-per-verified-artifact they become comparable — a metabolism for computational organisms.
3. **Alignment with scarcity.** Stake protocols trust whoever holds tokens; PoPW trusts whoever demonstrably pays the thermodynamic cost of the public good. Contribution, not capital, accrues standing.

- basis: design_claim — these consequences are argued, not yet measured at scale.

## IX.4 Honest Limits

This paper will not overclaim. Known limits, stated plainly:

1. **RAPL measures the socket, not the truth.** A malicious operator can burn energy on useless busywork and seal it as "work." PoPW constrains, it does not eliminate, dishonesty; the ledger proves energy and hashing occurred, not that the work was wise. (See Part VIII, Threat Model — colluding-operator class.)
2. **Sensor locality.** Energy readings are local and root-mediated (`sudo` NOPASSWD wrapper). Remote auditors trust the reading's hash and timestamp chain, not the sensor. A multi-node heterogeneous-metering study is future work.
3. **No consensus protocol yet.** PoPW as stated is a *record architecture*, not a Nakamoto replacement. The open question — how receipts from many independent operators aggregate into a trust-minimized ordering — is deliberately out of scope for v1.4 and named here so its absence is visible.
4. **Tiny scale, single operator.** All measured figures (this section) come from a two-node tailnet. Generalization beyond that is design_claim until third parties run the loop.

## IX.5 Demonstration Path (QR Bootstrap)

The QR bootstrap (Part IV/F, artifact registry) is the first externally checkable instance of a PoPW receipt: a bundle of measured claims, sealed and anchored, that an unconnected third party verifies with no prior relationship and no recompute. Scanning the QR is the act of auditing the system's metabolism without installing it. Every PoPW idea in this section reduces, at the demonstration tier, to: *scan, fetch, hash, conclude*.

- basis: measured — bundle verification (`VERIFIED ... basis=measured`) reproduced locally in dry mode, 2026-12-06; the externally-hosted live URL is pending publication at time of writing (registry: OPEN).

## IX.6 Forward View: Mesh-Denominated Receipts

A sealed bundle small enough to ride a LoRa mesh (chain head, merkle root, expected hash) means a \$10 microcontroller with no internet can hold a verifiable summary of remote computation. If PoPW receipts become the gossip primitive of an offline-first network, the network's trust is priced in Joules at the edge — the closest computational analogue yet proposed to the permaculture doctrine that a system's health is measured by how it stores and reinvests its energy.

- basis: design_claim — mesh delivery of sealed-bundle summaries is architecturally specified; no over-air receipt has yet been delivered.

---

## Appendix C addition (Correction Log)

| date | change | basis |
|---|---|---|
| 2026-12-06 | Added Part IX (Proof of Provable Work). All measured figures (412 OTS tips, RAPL joules_delta, 187:1 action-success over 205 cycles, cross-device zero-recompute receipt) drawn from WORK_LOG/ledger receipts on 2026-12-06; aggregation-into-consensus explicitly deferred and named as out of scope. Live QR URL remains OPEN in the artifact registry. | measured |

## Title-page revision line

Rev. v1.4.1 — 2026-12-06 — adds Part IX (PoPW: Joules a Joule). All additions carry basis labels; no v1.4 text altered.

