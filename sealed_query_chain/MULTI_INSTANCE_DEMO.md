# Multi-Instance Convergence Demo: Same Question, Two Nodes, Verified Agreement

This walkthrough demonstrates the core sealed query chain property: **two independent instances asking the same question produce verifiable results that can be cross-checked without trusting either node's honesty.**

## Scenario Setup

Two devices participate independently:
- **Node A**: OptiPlex 3060 hub (maintainer's primary machine)
- **Node B**: Cousin Mike's tablet (Termux on Android, pure Python bootstrap)

Both initialize from the same genesis root hash (`632428e3a965e02e...`) ensuring shared cryptographic ancestry before any questions are asked.

## Step-by-Step Walkthrough

### Step 1: Both Instances Initialize Independently

```bash
# On Node A (optiplex):
python3 tools/independent_instance_bootstrap_pure.py init
# Output: INITIALIZED WITH ONLINE VERIFICATION | Embedded: *** Remote verified: ***

# On Node B (tablet via Termux):
python3 independent_instance_bootstrap_pure.py init
# Output: INITIALIZED OFFLINE (embedded genesis only) | Embedded: ***
# (Works even without internet—embedded fallback enables air-gapped operation)
```

**What this proves:** Genesis anchoring is device-independent. Neither node trusts the other; both trust only the shared Merkle root they each independently verify against their own embedded constant or fetched remote copy.

### Step 2: Node A Asks Question and Seals Result

```bash
# On Node A:
python3 tools/independent_instance_bootstrap_pure.py ask "What is the superlinear triad relationship to cache-chain-router?"
# Output: SEALED LOCALLY. Question: What is the superlinear... Hash: d2b3f546678f5f9a... Prev linkage: GENESIS Position in chain: #1
```

Node A now has a sealed record containing its FTS5-retrieved answer plus cryptographic hash binding it to prior chain state.

### Step 3: Node B Asks SAME Question Independently

```bash
# On Node B (tablet):
python3 independent_instance_bootstrap_pure.py ask "What is the superlinear triad relationship to cache-chain-router?"
# Output: SEALED LOCALLY. Question: What is the superlinear... Hash: [DIFFERENT HASH from Node A] Prev linkage: GENESIS Position in chain: #1
```

Node B produces its OWN sealed result using its OWN local FTS5 hub (or empty hub if freshly initialized). The hashes will differ because retrieval evidence differs—but the QUESTION field is identical and both link to GENESIS as parent.

### Step 4: Cross-Verification Without Trusting Either Node

Share both sealed records (via git commit, IPFS pin, USB transfer, or email):

```json
// Node A's record (excerpt):
{"schema":"sovereign_query_record_v1","question":"What is the superlinear triad...","prev_hash":"GENESIS","record_sha256":"d2b3f546..."}

// Node B's record (excerpt):  
{"schema":"sovereign_query_record_v1","question":"What is the superlinear triad...","prev_hash":"GENESIS","record_sha256":"f867d710..."}
```

Any third party receiving BOTH records can:
1. Verify both have identical `question` fields → same inquiry made
2. Verify both have `prev_hash: "GENESIS"` → both descend from shared root
3. Independently recompute each record's sha256 → confirms neither was tampered with post-sealing
4. Compare retrieval_evidence arrays → shows WHERE each node sourced its answer from

**Critical insight:** Even if Node A's answer and Node B's answer DIFFER semantically, the cryptographic structure makes that disagreement VISIBLE and TRACEABLE rather than hiding it behind authority claims. Disagreement becomes data worth investigating, not noise requiring suppression.

### Step 5: Fork Creation When Answers Diverge

If Node B disagrees with Node A's interpretation:

```bash
# On Node B:
python3 independent_instance_bootstrap_pure.py fork --dissent "Natural draft insufficient for commercial loads per alternative evaluation" --reason "evidence_interpretation_divergence"
# Output: FORK CREATED: fork-abc123def456 | Parent: d2b3f546... | Saved: ~/.openroot_sovereign/forks/fork-abc123def456.jsonl
```

Now three artifacts exist describing the same epistemic event:
1. Node A's original sealed answer (mainstream position)
2. Node B's dissenting fork (alternative position)  
3. The shared parent record linking both to common ancestry

Third parties evaluate which better predicts future empirical reality when P1 replication data arrives—not based on who said it first but based on alignment with measurable outcomes.

## Why This Matters for World-Saving Appropriate Tech

The scenario above scales naturally to community deployment:

| Scale | Instances | Convergence Mechanism |
|-------|-----------|----------------------|
| Individual + family | 2-5 nodes | Direct file sharing via USB/email |
| Neighborhood co-op | 10-50 nodes | Local git repo or LAN sync |
| Regional network | 50-500 nodes | Public GitHub/IPFS mirror + voluntary contribution review |
| Global meta-mesh | Unlimited nodes | Recursive verification through accumulated ancestor chains |

At every scale, the invariant holds: **no participant needs to trust any other participant's honesty.** They trust only cryptographic bindings they can independently verify. Social coordination happens ON TOP of verified infrastructure, never INSTEAD OF it.

## Connecting to Existing OpenRoot Components

This demo integrates seamlessly with previously built systems:

- **Sealed Query Chain** (`sealed_query_chain/`): Demonstrates single-node version; multi-instance extends concept across devices
- **Invariant Validator** (`tools/invariant_validator.py`): Ensures all cross-node records comply with schema contracts preventing incompatible branch creation
- **Fork Manager** (`tools/fork_manager_v0.py`): Provides CLI tooling for managing divergent branches locally before potential publication
- **Meta-Mesh Genesis Root** (`receipts/meta_mesh_genesis_root.json`): Anchors all instances to shared cryptographic starting point enabling recursive ancestry verification
- **Archive Bundle Manifest** (`receipts/archive_bundle_manifest.json`): Catalogs complete artifact corpus under single Merkle root for bulk integrity verification

Each component serves the larger goal: making appropriate technology knowledge portable, durable, and independently reproducible without central authority dependency while preserving space for legitimate disagreement as productive signal rather than threatening fragmentation.

## Next Steps After This Demo

For hands-on practice:
1. Set up two devices (any combination of phone/laptop/tablet works)
2. Run `init` on both → verify both show matching genesis reference
3. Ask same question on both → compare sealed outputs
4. Create intentional dissent fork on one device → export and import on other → run `diff` command
5. Observe how disagreement remains visible+traceable rather than forcing false consensus

The entire workflow requires zero installation beyond standard Python runtime. No accounts, registrations, permissions, or approvals needed. Just clone, run, observe, learn.