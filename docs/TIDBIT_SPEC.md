# TIDBIT_SPEC (Stage 1, draft v1)

Status: DRAFT for operator review. Nothing here is integrated into any database, pod or ledger.
Legend: **INHERITED** = exists in a recovered or current artifact (named). **NEW** = no precedent found, flagged.
**UNVERIFIED** = the author could not read the artifact; the claim is carried from the operator's brief only.
Paths are relative to the repository root. No machine-absolute paths belong in this file.

## 0. Hash naming (accuracy note)

The column named `blake3` in existing cell databases holds BLAKE2b-256 (operator-verified). That is a naming error in those columns, not a use of BLAKE3. This spec calls the digest `blake2b256`. Existing columns are left untouched. `bin/tidbit_harvest_v1.py` prints a preflight scan of `bin/cell_schema.py` and compares the stored column with a fresh BLAKE2b-256; any disagreement is printed as UNVERIFIED, not resolved.

## 1. Definition

A **tidbit** is the smallest self-contained, sealed unit that does one thing, and it declares what it needs that is not inside it.

- Sealed unit = one file with sha256 + blake2b256 + size + mtime. INHERITED: `data/tidbit/optiplex_bin.db`, table `cells` (one row per file; 236 rows over `bin/`, built October).
- Self-contained unit that does one thing. INHERITED: `agape_bootstrap.py` `FILE_MAP` (each package is `__init__.py` + `core.py` + `setup.py` from embedded templates).
- Declaration of outside needs (`needs`). NEW. No recovered artifact lists external dependencies per unit. `needs: none` is a valid and checkable value.
- Disagreement named: the brief describes `cell_schema.py` as per-chunk cell hashing; `optiplex_bin.db` is per-file. Stage 1 uses the per-file grain only. Chunk grain stays with the pods. UNVERIFIED: how `cell_schema.py` chunks.

## 2. Schema (proposal; nothing created)

| Field | Status | Ancestor / note |
|---|---|---|
| rel_path, size_bytes, mtime, seen_at | INHERITED | `optiplex_bin.db` cells. Store repo-relative paths only (abs_path stays in the old DB, never in git). |
| sha256 | INHERITED | `optiplex_bin.db` cells.sha256 |
| blake2b256 | INHERITED (renamed) | `optiplex_bin.db` cells column labelled `blake3` (see section 0) |
| tag | INHERITED | `optiplex_bin.db` cells.tag. Tag vocabulary UNVERIFIED. |
| synergy_id | INHERITED | `optiplex_bin.db` cells.synergy_id; id format UNVERIFIED |
| source_repo, source_commit | NEW | provenance; no ancestor column. Current-stack precedent: `ledger/` receipts name commits. |
| src, act, dst | NEW | the S/A/D triple, section 3 |
| needs | NEW | section 1 |

Tables. INHERITED: `merkle(root_sha256, leaf_count)` (exists, unpopulated) and `synergy_edge(synergy_id, path_a, path_b, tag_a, tag_b)` (exists, 0 rows). Neither has ever been run, so there is no measured behaviour to inherit.

Edge rule. INHERITED (operator-stated recovered rule): identical sha256 implies a shared synergy_id. Tag grouping is applied as a second, separate edge kind. Derived ids are marked `derived_NEW`; conflicting old ids are flagged `derived_NEW_conflict` and never resolved silently.

## 3. Depends_on notation: Source / Action / Destination

Every tidbit declares `S:<what it reads>  A:<what it does>  D:<what it feeds>`.

- Ancestor: `020_universical_primes.json` (36 symbols x 3 positions = 46,656 three-symbol primes; 31 seeded axioms). 36^3 = 46,656 checks out arithmetically. UNVERIFIED: the author has not read that file.
- Assigning position 1 = Source, 2 = Action, 3 = Destination is NEW. The brief says the notation is "informed by" the grammar; no recovered text assigns those meanings.
- The 46,656 symbol space is not adopted. Stage 1 uses free-text S/A/D only. Any encoding into symbols is a later, separate decision.

## 4. Receipt: claims-merkle envelope

INHERITED from `BENCHMARK_RESULT.json` (agape-primitives, commit 702d6354). Observed structure: top-level `merkle`; `payload.claims[]` with fields `name, value, unit, basis, notes`; `payload.extra` with `backend` and `trace_merkle`; `payload.ts`. Observed `basis` values: `measured`, `estimate_a15`, `landauer_lower_bound`.

Disagreements, named and not resolved silently:

- The brief lists the estimate basis as "estimate"; the artifact says `estimate_a15`. This spec follows the artifact.
- The artifact labels `synergy = 1.88` as `measured` while `extra.backend = mock`. Proposed rule, NEW: a claim may not carry basis `measured` when `extra.backend` is `mock`. A mock run uses basis `mock_run`.
- `etaledger.merkle_root` (in `agape_bootstrap.py`) hashes hex-text at the leaf level and raw digests above it. Whether the file's `merkle` field was produced by that function over `claims` is UNVERIFIED. Any receipt must name its merkle algorithm explicitly. NEW.
- `capture()` in the same file multiplies a Landauer bound by 1e6 "for readability". It is not a measured joule and must not appear with basis `measured`.

A composed tidbit set is valid only with: the claim list, a merkle root over the claims, a trace merkle over the run, the backend name, and a timestamp.

## 5. Composition ladder

Level names: `bits | functions | systems | infrastructure | global`. Source: the operator's `compounding_log` stage vocabulary. UNVERIFIED: no occurrence of `compounding_log` or these five words as a ladder was found in the eight readable files of agape-primitives (`agape_bootstrap.py`, `agape_crew.py`, `real_llm_runner.py`, `demo_integration.py`, `BENCHMARK_RESULT.json`, `PATH_INVENTORY.yaml`, `README.md`, `LATTICE.md`). Its true location is open.

- Disagreement: the one order-raising mechanism found, `etaledger.raise_order`, is iterative hashing, not a staged ladder.
- Stage 1 operates at `bits` only (one sealed file = one tidbit). Promotion rules between levels are not defined and are not invented here.

## 6. Ancestor defects not inherited

Observed in agape-primitives at commit 702d6354:

- `etaledger.core.commit` calls `json.dumps` but the template imports only hashlib, math, time: a NameError when called.
- `agape_crew.py`, `real_llm_runner.py` and `demo_integration.py` call `measure(useful_j=..., human_j=...)`, but the template signature is `measure(useful, human)`.
- `real_llm_runner.py` and `demo_integration.py` call `tracker.worst()`; the template's `BottleneckTracker` has a `bottleneck` property and no `worst()`.
- On GitHub the three package names (`etaledger`, `fractallattice`, `agaperesonance`) are zero-byte entries at repo root, so the generated packages are not in the remote tree. The local clone's contents are UNVERIFIED.

## 7. Inherited vs new

- INHERITED: file-grain sealed cells; hash and tag columns; `merkle` and `synergy_edge` tables; identical-sha256 edge rule; claims-merkle envelope with `basis`; self-contained template units.
- NEW: `needs`; S/A/D position meanings; `source_repo` and `source_commit`; same_tag edges and derived ids; the mock-backend basis rule; explicit merkle-algorithm naming.
- UNVERIFIED: `cell_schema.py` algorithm and chunking; tag vocabulary; `020_universical_primes.json` contents; `compounding_log` location; local clone state.

## 8. Open items

1. Where is `compounding_log`? Until found, section 5 stays marked UNVERIFIED.
2. Does `cell_schema.py` hash whole files or chunks? Harvest preflight only reports text matches.
3. Which tags exist and what do they mean? Needed before same_tag edges carry weight.
4. Integration into `optiplex_bin.db` or any pod requires separate operator approval after reviewing proposals.
