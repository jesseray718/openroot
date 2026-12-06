# OpenRoot — Offline User's Manual v1

*For the person who finds this with no internet, no account, and no patience for jargon.*

---

## 1. What OpenRoot is (five lines)

OpenRoot is a system that does computational work — models, retrievals, measurements — and saves a **sealed receipt** for every step: what was done, when, how much energy it took, and a cryptographic hash binding it all together. The receipts chain to each other and are periodically anchored into the Bitcoin blockchain, so anyone can later verify the work happened exactly as claimed **without redoing it and without trusting anyone**. The goal is knowledge — shelter designs, thermal math, how-to guides — that carries its own proof of authenticity. Everything here runs offline. The cloud is optional, not required.

## 2. Two kinds of statements — always labeled

Everything OpenRoot publishes carries a **basis** tag. Learn these first:

- `basis: measured` — a real recorded event: energy metered, a hash computed, a timestamp anchored. Backed by a receipt you can check.
- `basis: design_claim` — an intention or argument. Honest, but not yet proven by measurement.

If a document doesn't say which, don't trust it. That rule applies to this manual too.

## 3. Verify a sealed bundle (QR bootstrap)

You found a QR code or a bundle of files (`payload.json`, `claims.jsonl`, `ots_tip.jsonl`, `verify.sh`). On any Linux, macOS terminal, or Android with Termux:

```
sh verify.sh
```

Expected result:

```
VERIFIED: OpenRoot sealed claims intact (basis=measured, sha256)
```

That command hashed the claim files and compared them against the hashes sealed inside `payload.json` when the bundle was created. If any byte changed in transit or by tampering, you get `MISMATCH` and `VERIFY FAILED`. No internet is needed after download; nothing is uploaded; nothing is installed.

To also confirm the bundle is anchored into Bitcoin history, look for the OpenTimestamps `.ots` receipt (if included) and check it with any public block explorer or the `ots` tool when you have connectivity.

## 4. Run the system yourself

Minimum viable OpenRoot on a spare machine (or Termux on a phone):

1. Clone the repository (or unpack the bundle — git is not required to *use* sealed artifacts).
2. Everything in `bin/` is a tool with a `MODE` gate. **Dry first, always:**
   `MODE=dry bash bin/<tool>.sh`
   Dry mode reads and validates but never deletes, moves, or publishes.
3. Only when dry passes: `MODE=live bash bin/<tool>.sh`.

The gate is the safety philosophy in one word: no tool performs irreversible actions unless you said `live`, after you saw `dry` succeed.

Key tools:

| tool | does |
|---|---|
| `bin/qr_bootstrap_v1.sh` | packs sealed claims into a verifiable, QR-shareable bundle |
| `bin/openroot_usb_flow_v1.sh` | evidence-gated dedupe of a USB stick (dry = report only) |
| oscillators (`sovereign_oscillator_v2.py`, `agape_oscillator_v2.py`) | autonomous cycles that observe, act, and append hash-chained receipts |

## 5. Where the records live

- `WORK_LOG.md` — human-readable receipt trail, newest at the bottom.
- `ledger/receipts/ots/` — Bitcoin-anchored tips.
- `oscillator/sovereign_optiplex/` — action and proof chains (`proven_action_chain.jsonl`, `proven_proof_chain.jsonl`).
- Every receipt is a line of JSON with hashes and timestamps. Read them with any text editor; verify them with `sha256sum` and patience.

## 6. Doctrine (why it works this way)

1. **Gate first, receipts after.** No destructive action without a dry run and a record.
2. **Payload never in git.** Large data moves by sync/direct transfer; git carries the small, the source, and the proof.
3. **Measure, then claim.** Energy (RAPL), time, bytes — recorded in the receipt, labeled by basis.
4. **One lineage.** One canonical copy of each tool; copies cite their origin; backups are verifiable (sha256 manifests).
5. **Free forever.** The knowledge and its proofs are open. Nobody ever has to pay. Those who want to support the work can — but access never depends on it.

## 7. Troubleshooting

- `MISMATCH claims` → the file was altered or incompletely copied. Re-download; compare sizes.
- `verify.sh` prints nothing → check it sits in the same folder as `payload.json`.
- A tool refuses to run → it is almost certainly telling you to set `MODE=dry` first. That's not an error; that's the doctrine.
- `qrencode: command not found` → `apt install qrencode` (or `pkg install qrencode` on Termux).

---
*v1, basis: design_claim for doctrine, basis: measured for every tool command listed (each was executed and recorded in WORK_LOG.md, 2026-12-06). This manual is itself a tidbit candidate: seal it, hash it, and it proves the system that produced it.*

