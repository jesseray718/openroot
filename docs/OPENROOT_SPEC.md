OPENROOT SPEC (v1, 2026-12-02) - docs/OPENROOT_SPEC.md
Source: the OpenRoot whitepaper v1.4 + Appendix H, the commons pack v20261102c, the Context Bridge handoffs and the IPFS/QR transcript. Items I could not confirm in those sources are marked UNVERIFIED. Do not resolve them by guessing.

A. MISSION AND BOUNDARY
OpenRoot is a local, hash-anchored architecture that turns accumulated knowledge into sealed, verifiable, recombinable units. It is the infrastructure layer of AeroCement Commons: an open fabrication platform and permanent registry of open designs. The five survival pillars and design vocabulary (open-cell aerocement panel, passive solar absorption, stack-effect airflow to thermal mass, geodesic geometry, ferrocement tanks, aquaponics) belong to the domain content, not the app logic.
Boundary: computational receipts (hashes, chains, replays) and instrumented physical test records (calibration, conditions, uncertainty, failure modes) are separate evidence classes. Software rigour must never be shown as physical certification.
Thirteen non-claims the UI must respect: hashes prove integrity not truth; a Merkle root proves a defined leaf set, not an unbounded corpus; zero-recompute applies only to deterministic pinned computation; LLM outputs are sealed with evidence not proven; preference/taste/value stay human; anchoring proves existence by a time, not availability; authorization and licensing need a layer above integrity; energy accounting measures device energy not usefulness; synergy search is invalid until outcomes are defined; small probe samples are evidence, not population statistics; chain verification is a dated point-in-time measurement; physical systems are verified by instrumentation; a registry receipt proves bytes and locations at a time, not canonicity.

B. HASH FAMILIES AND THE DIGEST-FLOW RULE
- SHA-256: the external boundary (git objects, OpenTimestamps, any outside verifier, composed-set roots).
- BLAKE3: fast internal currency, per-file and per-tidbit seals. Range proofs need retained or recomputable tree material; a stored root alone proves file identity, not ranges.
- BLAKE2b-256 (32-byte digest): legacy pod-cell body hashes and some ledger chains. KNOWN FOOTGUN: in legacy pods the column named blake3 actually holds BLAKE2b-256. New schemas must name the algorithm in a column (hash_algo) and never reuse the name.
Digest-flow rule: pod-cell Merkle trees hash BLAKE2b-256 leaves; tidbit file-grain trees hash BLAKE3; composed-set roots hash member SHA-256s. Roots from different families are never intermixed without a recorded transcode. Status: design-confirmed, derivation-code UNVERIFIED (how legacy tid/parent_tid are computed was not read). Treat merkle defaults as provisional.
Test vectors for the in-app self-test (published standard values; confirm in the Status page): SHA-256("abc") = ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad. BLAKE3("") = af1349b9f5f9a1a6a0404dea36dcc9499bcb25c9adc112b7cc9a93cae41f3262.
Merkle proof length (binary tree) = ceil(log2(n)): 66 entries -> 7, 1,872 -> 11, 32,422 -> 15 (measured on the live ledger and pod; use as a unit test).

C. THE TIDBIT RECORD (openroot.tidbit.v1) AND THE SEAL-MATERIAL BOUNDARY
Fields: tidbit_id, version, kind (text|code|config|note|script|data|model|receipt), content, path (relative), sha256, blake3, size, mtime (UTC ISO), provenance{repo, commit, snapshot_root, file_blake3}, semantics{source S, action A, destination D, tags}, dependencies{required[], optional[]}, energy{rapl_joules, landauer_bits, landauer_J}, receipt{claims_merkle_root}, basis, blake3_mode (NON-HASHED operational column).
Seal-material boundary (normative): the digest that makes the tidbit_id covers the canonical record EXCLUDING tidbit_id itself and EXCLUDING blake3_mode. Verification strips the same two fields before recomputing. History: the first draft put the id inside its own digest material, so verification could never pass; it was caught by a seal->verify round-trip gate before any production record shipped. Therefore: implement the round-trip as a visible self-test and run it on app load.
Canonical JSON: sorted keys, separators (",",":"), UTF-8, no NaN, timestamps in UTC ISO-8601. State the canonicalization version inside the record.

D. SELF-SIMILAR POD SCHEMA (proposed DDL; verify against a real pod before relying on it)
One cell table shape at every level. Legacy pods pair these columns: tid, level, parent_tid, prev, kind, payload_ref, blake3(mislabelled), sha256, plus an FTS5 table cell_fts(tid, body) with BM25 ranking. New design:
CREATE TABLE cell (
  tid TEXT PRIMARY KEY,         -- derived from level|kind|parent|salted body hash; derivation recorded in meta
  level INTEGER NOT NULL,       -- 0 repo/snapshot, 1 file, 2 chunk, 3 tidbit, 4 pathway/receipt, 5 composed set
  parent_tid TEXT,
  prev TEXT,                    -- previous sibling tid (positional continuity)
  kind TEXT NOT NULL,
  body TEXT,
  payload_ref TEXT,             -- relative path or ledger ref, never absolute
  sha256 TEXT NOT NULL, blake3 TEXT NOT NULL, body_hash TEXT NOT NULL, body_hash_algo TEXT NOT NULL,
  size INTEGER NOT NULL, mtime TEXT NOT NULL,
  metadata TEXT NOT NULL DEFAULT '{}'  -- JSON: basis, source, S/A/D, tags
);
CREATE VIRTUAL TABLE cell_fts USING fts5(tid UNINDEXED, body);
CREATE TABLE pod_meta (key TEXT PRIMARY KEY, value TEXT);  -- schema version, hash algos, tid derivation, build id, root
Rules: every cell gets an FTS5 row, so every keyword in every cell is searchable; a sealed pod is opened read-only and treated as mode 444; no UPDATE/DELETE on sealed pods (supersede with a new pod build; mirrors are held, not deleted); the pod build id and file sha256 are recorded in a registry. Chunk-grain pods and a logical-grain tidbit DB are different grains; label which one a number came from (measured: canonical pod 32,422 cells / 1,981 files; an earlier build 32,170 / 1,961).
Retrieval pipeline (whitepaper v1.4): stopword-filter the question; per-word FTS5 MATCH top 400; first 40 distinct tids; reciprocal-weight scoring per word (reconstructed from a garbled capture as 1/(1+len(hits)); UNVERIFIED - confirm against the source before coding); top-8 evidence packet; first 300 characters per cell; the model answers ONLY from that context. Fidelity test: 24 of 24 on the recorded 24-route probe (a sample, not a population statistic). FTS5 alone is the zero-AI "locate" tier; model synthesis costs joules (one measured ask: 7,623 J in 187.8 s on the CPU-only workstation).

E. LEDGERS, CHAINS, RECEIPTS
Hash-chain row: seq, event, payload fields, created_at (UTC), hash_recipe (e.g. sha256_v1, blake2b256_v1), prev_hash, self_hash. self_hash covers the row WITHOUT the self_hash field. Chains span eras, so verify each row against its own declared recipe. Genesis prev = "GENESIS". Verify: seq contiguous, prev_hash matches the previous self_hash, recomputed self_hash matches. Report as "verified as of <date> by <checker sha>".
Receipt envelope (claims-merkle): claims[] each {name, value, unit, basis, notes}; Merkle root over claims; trace Merkle over the run; backend name; timestamp. A mock backend may not carry basis "measured".
Tiers for the "crypto blockchain": (1) local per-entry hash chain (existing chains: pathways, Newton chain, thermal ledger, sealed-autodossier chain); (2) Merkle checkpoints every N entries; (3) external anchoring of tips via OpenTimestamps (a proof stays pending until Bitcoin confirms, then must be upgraded; it proves existence by a time, not truth or availability). Whether to also write to a public chain, or run a multi-writer network, is UNDECIDED. Build nothing that writes to a public chain without my explicit go-ahead; any other optional anchor is marked optional.

F. TRUSTED ZERO-RECOMPUTE AND CROSS-DEVICE VERIFY
For a pinned deterministic function: if code hash, input root, environment pin and output root all match a previously verified result, accept the cached output. This proves the output came from this code, over these inputs, in this environment. It does not prove correctness, optimality, truth or value.
Non-deterministic compute (LLM generation) cannot be proven by input matching. Seal it with evidence: prompt hash, model identity (name, Ollama digest, quantization, sampling params, prompt-template hash), evidence-packet hashes, answer hash, measured energy, timestamp, replay result. Replay serves a cached answer only after re-verifying evidence hashes, resolver identity (pinned scorer hash), chain tip and the correction/supersession layer; any mismatch is HELD, not failed. Planned: a supersedes_id field so replay can refuse a superseded answer.
Measured demonstration (2026-11-30): a dossier generated on the workstation by a local generator/verifier pair (qwen2.5:3b generating, granite4.1b critiquing - different model families) was sealed as tidbit tde7a7c53..., chain tip 538ae73a... (OTS-stamped, pending), and verified on an Android phone from about 7 KB of artifacts: four checks (seal recompute, sha256, blake3, byte count) all True, no network, no model. Payoff measured only at single-artifact scale. The claim "small local model + curated evidence rivals a frontier model" is hypothesis_pending_bench until the ten-question Appendix-F bench exists.
Verify bundle (design): openroot.bundle.v1 = { record, content, optional chain_rows[], optional merkle_proof, optional ots_ref }. The Verify page accepts a file, pasted JSON, or QR frames, and shows each check with algorithm names and a verdict: VERIFIED or HELD(reason).

G. AUTODOSSIER LOOP
Stages: gather context (work log tail, manifest, recent commits) -> generate (generator model) -> critique (a DIFFERENT model family) -> revise once -> seal as tidbit -> append chain row -> replay-verify from disk alone. Observed (n=1, measured): single-shot generation by a small model degenerated (repeated line, invented commands); the generate-critique-revise cycle produced coherent, self-qualifying output. Daily run at 08:00 on the workstation; hourly power/time anchor loop separately. Bugs the gates caught (keep as test cases): self-referential seal id; a stray argument shifting into max_tokens (HTTP 500); stale-branch traps; environment variables leaking a model name into a launched process.
The browser app does not run the loop in Stage 1-6. Later, an optional Ollama connector may call a configured endpoint. Whether a hosted HTTPS page may call a local or tailnet HTTP Ollama endpoint (mixed content, CORS via OLLAMA_ORIGINS, private-network preflight) is a hypothesis: build a connectivity probe that prints the exact error body.

H. SEALED PATHWAYS
Pathway entry: seq, event PATHWAY_RECORDED, name, actor, steps[], evidence[{path, bytes, sha256}], notes, dangerous[], parent_seq, created_at, prev_hash, entry_hash. Commands to mirror in the UI: record, list, show, search, verify, export-md. Destructive-looking steps are refused unless an explicit allow flag is set after review; pathways are replayed by a human step by step; nothing auto-runs. Verify checks seq, prev_hash and recomputed hash; tampering one step must fail. A refinement records parent_seq so improvements compound linearly and stay hash-verifiable. Compounding loop (the commons "front door"): observe -> fix -> record -> share (regenerate PATHWAYS.md) -> replay and refine.
Query pathways are a second chain: normalized question, evidence snapshot, resolver hash, model identity, answer hash, joules, seal.

I. OPENROOT COMMONS (stance and rules)
Absolute Commons: protocol, tools and knowledge are free; no paid tiers; value is proven at verification and returned at creation. Evidence rules: raw evidence is never overwritten; every imported artifact has a SHA-256; AI output is a proposal, not canonical evidence; SQLite databases stay local; JSONL, Markdown, manifests and receipts are safe to synchronize; nothing is committed or pushed without human review. Publishing boundary: local tools may create task files, query evidence, run local models and prepare proposals; they never, without explicit human approval, commit, push, open or merge PRs, delete evidence, spend money or run destructive commands. Handoff seed principles carried over: serve the lowest node first; metadata is an open-source asset; love keeps no record of wrongdoing (design reading: failures are logged as lessons, never as blame).

J. MODULAR TURING TIDBITS, SAD GRAMMAR AND THE COMPOUNDING LADDER
Tidbit = smallest sealed, self-contained unit that does one thing and declares what it needs. SAD = Source, Action, Destination. Edge rule for the synergy graph: two tidbits connect when one's Destination feeds another's Source. Controlled vocabulary: edges are created only from vocabulary members (free text fails graph closure). Inherited grammar: 36-symbol alphabet x 3 positions = 46,656 compositions, seeded with 31 verified axiom mappings (shape inherited, symbolism not). Dependencies are REQUIRED or OPTIONAL; stage-3 closure walks required only (a polynomial graph walk).
Compounding ladder: bits -> functions -> systems -> infrastructure -> global. Each promotion is an order-raising recursive expansion (L-system style a -> abc). One verification rule works at every depth (the chain-walk validates a 1-entry and a 1,872-entry ledger with the same code); a tree of sealed units and its flattened chain are the same structure. Cost concentrates at seams (does output of level 5 fit input of level 1?) and loops; test there. Inherited primitives: a six-step pipeline translate -> analyze -> feedback -> synthesize -> validate -> amplify; atomic ops READ, PROCESS, STORE, VERIFY, OUTPUT, FEEDBACK chained per tier.
Roadmap: Stage 0 cross-device dedupe (record-only; a phone inventory counted 135,582 files under a too-narrow filter, so filter first, hash second); Stage 1 tidbitize one repo with SAD hand-annotation pilot (1,020 files); Stage 2 a second repo ("aperture-mesh"), exact duplicates by BLAKE3, near-duplicates by shingle+FTS; Stage 3 required-dependency closure and one sealed synergy receipt; Stage 4 synergy search ONLY after outcomes are defined and pinned.

K. SYNERGY, r = 1, c = 0, AND ENERGY ACCOUNTING
Mission metric: eta = useful_joules / human_joules (maximize). Handoff law: R = 1.0 and coordination cost C = 0 ("zero-friction cooperation"). Treat R = 1 and C = 0 as the TARGET STATE to measure the gap against, not as constants to print. R and C must be computed from logged events (useful outputs verified, human minutes with their own basis, retries, conflicts, hand-offs); show "not measured" until data exists.
Energy modules (never collapsed into one ratio): rapl_joules (measured device energy, wrap modulus required at every meter site: max_energy_range_uj = 262143328850), landauer_bits + landauer_J (lower bound at a stated temperature; example receipt 4,648 bits at 298.15 K = 1.3262e-17 J), useful_output (a defined verified outcome), human_effort (minutes, own basis).
Cooperation formula (reconstructed from a garbled capture; UNVERIFIED - confirm from source): coop = useful_output_to_least_node / (human_effort * (1 + extraction_penalty)). It maximizes useful output delivered to the least-served node and penalizes extraction.
Synergy measurement (Context Bridge): s = output_total / sum(output_i) of the parts; s > 1 means the composition yields more than its parts. A mock run once reported 1.88x; mocks are not measurements. Marginal synergy = new reachable outcomes per unit of pinned complexity. Stage-4 score (exact formula is in whitepaper Appendix D / Stage 4 and was garbled in my capture; UNVERIFIED): score(S) = f(new_outcomes(S) vs baseline_outcomes, joules, sealed_bytes, dependency_count), objective pinned first; size-maximization is rejected.
Algorithmic representation to implement later (synergy.ts): nodes = tidbits with S/A/D; edges by the edge rule; required-dependency closure by BFS; composed-set root = Merkle over member SHA-256s; synergy score refuses to run until an outcome schema is pinned and registered.

L. THE 12 PERMACULTURE PRINCIPLES (Holmgren) AND THEIR SYSTEM MAPPING
Principles 1-4 mappings come from the project's own quiz material; 5-12 are my DESIGN PROPOSAL (label as design_claim until the owner confirms).
1 Observe and interact: meter before acting (RAPL joules, status probes, read-only first). 
2 Catch and store energy: literally, passive-solar thermal mass; figuratively, cached sealed pathways.
3 Obtain a yield: each cycle must produce a verified artifact (example: a 138 J sealed cycle was the cheapest sealed knowledge acquisition observed).
4 Apply self-regulation and accept feedback: generator/verifier pair; HELD-not-failed replay; correction gate.
5 Use and value renewable resources and services: offline-first, owned hardware; cloud is an optional accelerant. (proposal)
6 Produce no waste: park, supersede and dedupe; reclaim duplicates only by plan. (proposal)
7 Design from patterns to details: provenance Merkle top-down; SAD grammar before individual tidbits. (proposal)
8 Integrate rather than segregate: synergy graph, shared tidbit library across repos and devices. (proposal)
9 Use small and slow solutions: one stage at a time; tiny sealed units. (proposal)
10 Use and value diversity: different model families for generator and verifier; multiple hash families. (proposal)
11 Use edges and value the marginal: test the seams between levels and devices where failures concentrate. (proposal)
12 Creatively use and respond to change: versioned supersession, never overwrite. (proposal)
The ethics behind them (earth care, people care, fair share) correspond to: sustain the commons, serve the lowest node first, return value at creation.

M. IPFS + QR BOOTSTRAP
Pipeline: bundle the dependency-free core (toolkit, parsing scripts, genesis/manifest) into a deterministic archive (tar + zstd/gzip, sorted entries, fixed mtimes) -> compute SHA-256 -> add to IPFS to get a real CID -> encode a short URI plus the expected SHA-256 into a QR code -> a fresh machine scans it, fetches by CID from any gateway or peer, VERIFIES the hash BEFORE unpacking, then initializes and verifies the genesis Merkle root. QR capacity is small (a few KB at most), so the QR carries only: ipfs://<CID>, the expected sha256, optional OTS reference and version label; the payload travels over IPFS.
Honesty rules: a prior script printed a placeholder CID when no IPFS daemon was running. The app must show "CID not computed" unless a CID was really produced (daemon, or in-browser UnixFS import). A gateway is untrusted transport: verify bytes against the expected hash. The earlier boot script can bootstrap from an OPENROOT_BOOTSTRAP_CID environment variable if the workspace is missing; the PWA equivalent is a Bootstrap page that takes a scanned or pasted payload.
Availability is not solved by a CID: pinning/replication remain operational obligations.

N. APERTURE MESH (UNVERIFIED)
In the sources I found, "aperture-mesh" appears as the planned second repo for Stage 2 recurrence detection, and "Aperture Mesh AeroCement" as a notes heading about open-cell gel-aerated carbon cement and a household-scale cascade becoming a node in a worldwide mesh of self-verifying energy-and-knowledge clusters (the minimal first build was not established). No authoritative definition was found. Ask the owner for one paragraph before building anything named Aperture Mesh.

O. INTEGRITY VERSUS AUTHENTICITY
Merkle roots give integrity (these bytes are these bytes). They do not establish who created a tidbit, whether they were authorized, licensing, or fork canonicity. Signatures, keys and namespace policy sit in a later layer (key management is out of scope for now). The deterministic core runs on integrity alone.

P. KNOWN OPEN THREADS (do not "fix" in code)
Two working trees serving two remotes; remaining OPEN registry entries (needle-scan method: search a 12-hex id across local SQLite DBs read-only, row-probe, verify payload on disk, write receipt); whitepaper v1.4 landing (an earlier capture was v1.3, truncated at a 50,000-byte clipboard cap); cross-device dedupe canonicalization (19,172 clusters recorded, none processed); a guard so manifest generators never output .env destinations; phone census filter tightening; the Appendix-F ten-question bench (specification only; the repo's older 100-question script deletes pods and is disqualified).
