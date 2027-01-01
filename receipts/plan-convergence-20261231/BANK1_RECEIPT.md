# BANK 1 RECEIPT — Foundations (2026-12-31)

Operator approvals exercised: INF-2 pin direction · git treatment of plan dir · Bank-1 continue gate.
Basis discipline: every figure below basis=measured unless labeled; zero MODEL-PRIOR→MEASURED
promotions occurred this bank (gate c attested at §5).

## INF-2 — roster re-pin to abliterated seat [measured, operator-approved]

- Model file hardlinked (not copied) into seat path, HF-cache-gc-proof:
  /home/jesse/models-crew/Huihui-Qwen3.5-9B-abliterated-Q4_K_M.gguf
  sha256 bb30f918bfeb0b3141187f588baaca7faf554cb8565fc6c2869ec032d8f54134
  bytes 5,627,044,800 · link count 2 · sha recomputed post-link: MATCHES blob-name hash.
- Mid-operation incident, caught and fixed: first `ln` attempt produced a 76-byte DANGLING
  symlink (relative target broken at models-crew depth). Detected via stat before any consumer
  touched it; replaced with hardlink to the real blob. No seat or dispatcher consumed the bad
  link (none were running dispatch at the time).
- roster.json re-pinned: all four roles (coder/verifier/synthesizer/analyst) → abliterated pin.
  Backup: ~/openroot/state/crew/backups-20261231T*/roster.json. Old pins preserved verbatim under
  retired_pins[*_pre-20261231] per existing convention. Comment field records the decision + date.
- Consistency note: live seats :8085/:39091 already serve this exact model (/v1/models measured),
  so pin-vs-live conflict is resolved in the direction of reality. :8010 still DEAD — crew_dispatch
  CREW_PORTS unchanged (8010/8014/8016); bringing those up is a separate operator action
  (systemd llama-9b.service exists but disabled/inactive; NOT started without authorization).

## INF-3 — POSC dry cron [measured]

- crontab was EMPTY; now contains exactly one added line (idempotent replace, grep-count=1):
  `15 4 * * 1 MODE=dry bash $HOME/github/openroot/bin/pod_oscillator_v1.sh >> …/cron.log 2>&1`
- MODE=dry default honored (script header verified). cron daemon active (measured). First dry run
  due Monday 04:15; dry diffs must be reviewed before any MODE=live promotion (standing rule).

## INF-4 — merkle digest family decision [measured]

- Decision: blake3 via isolated venv (NEVER --break-system-packages): ~/venvs/semantic-chain,
  package blake3 installed, default digest 256-bit confirmed (64-hex control test).
- Spec §5 fallback MERKLE-KDF=v1-b2b NOT needed on this host; constrained nodes without the venv
  still use the documented fallback — family recorded per row when used.
- Pilot rows carry merkle_root=NULL honestly (worked example has no payload cells to leaf-merkle).

## INF-1 — RAPL joule ledger: LIVE but MISROUTED [measured] — fix staged, restart needs operator sudo

- Discovery: openroot-rapl-sampler.service (root, enabled, active since Dec 30) IS sampling every
  5 s, but its script hardcodes `BASE = Path("$HOME/openroot")` — literal `$HOME`, never expanded
  (same bug class as F-E). Live ledger is therefore at
  /home/jesse/openroot/$HOME/openroot/data/superlinear/rapl_samples.jsonl (root-owned, 22 MB,
  FRESH: last read ts 2027-01-01T00:01:44Z, delta_j 6.6567, watts 1.331, source=rapl).
  Canonical path /home/jesse/openroot/data/superlinear/rapl_samples.jsonl is STALE (last entry
  2026-12-19T12:12Z).
- Gate evidence (one measured read, as required): {"ts":"2027-01-01T00:01:44.516418+00:00",
  "energy_uj":187615303272,"delta_j":6.6567,"watts":1.331,"source":"rapl"} — basis=measured.
- Fix staged: both copies of openroot_rapl_sampler_v1.py patched ($HOME literal → absolute
  /home/jesse/openroot, comment records why; root service cannot use expanduser("~") — that
  resolves to /root). py_compile gate PASSED both copies.
- OPERATOR ACTION REQUIRED: `sudo systemctl restart openroot-rapl-sampler.service` (sudo needs
  password here; not attempted). Until restart, writes continue to the misrouted path. The stale
  canonical file and the misrouted file are both root-owned — merge/move also needs sudo; do NOT
  hand-merge as jesse. Joule-backing for ACRE stream stays BLOCKED until this restarts clean.

## claims_fts pilot shard landed [measured]

- ~/openroot/pods/derived/semantic_chain_pilot_v1.sqlite3 (NEW file; live writeback pod
  graded_answers_v3 untouched — quarantine-6 and cells-13 intact, verified by prior counts).
- Schema per SEMANTIC_CHAIN_SPEC_v1 §2 with ONE correction: FTS5 reserves `rowid` as a column
  name — pilot uses `seq UNINDEXED` instead. Spec erratum: §2 DDL should read
  `seq UNINDEXED`; recorded here per append-only convention (sealed spec bytes unchanged).
- Three-row worked example seeded (human/local-seat/planner); verification ran the §3 protocol
  with ZERO model calls: linkage OK, structure OK (row_hash re-derived from stored claims_json),
  semantic OK for all rows; claims_fts MATCH q_water_W → 1 hit; MATCH F2_verdict → 1 hit.
- Writer bug caught by the verifier during build (first attempt stored a different object than
  the one hashed — claims_json vs core mismatch); fixed by hashing exactly the stored core.
  This is the zero-recompute protocol earning its keep on day one.
- Shard sha256 prefix 3373cd6e… (36,864 bytes); chain head of pilot rows
  035f069c3b6b9832…738f29f09.

## Git treatment of plan dir [operator-approved; method chosen: relocate-copy]

- workareas/ is gitignored repo-wide (.gitignore:84). Chosen treatment: COPY the nine sealed plan
  docs to receipts/plan-convergence-20261231/ (tracked path, matches receipts/golden_seals
  convention) and commit from there. Originals stay in place so vault payload_ref resolution and
  sealed-sha integrity are undisturbed. No .gitignore change, no force-add precedent.

## Bank-1 gate attestation

(a) chain INTACT after all seals: see verify output appended to WORKLOG and below.
(b) INF-2 pin decision recorded: ✓ (this doc, sealed).
(c) zero accidental MODEL-PRIOR→MEASURED promotions: ✓ — nothing was promoted; the only measured
    addition is the RAPL read (new datum, not a promotion); pilot rows 2–3 remain model-prior.

Chain state at seal time of this receipt: verify_sessions_v1.py → rows/head recorded in WORKLOG
line appended with this bank.
