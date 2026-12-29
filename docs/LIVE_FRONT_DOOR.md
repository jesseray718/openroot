# OpenRoot Live Model Front Door

## What This Is

A point-in-time runtime verification demonstrating that the A15 → SSH → native OptiPlex bin/kai → Ollama pipeline returns exactly `KAI_ROUTER_OK` when queried.

**Important distinction:** This proves the *pipeline works*. It does NOT prove continuous uptime service availability. GitHub publishes the source code, not the running model service.

## Usage (Requires Specific Setup)

On a configured A15 device with Tailscale SSH access to the target OptiPlex:

```bash
openroot-live status
openroot-live ask "Your question"
```

Expected output includes `KAI_ROUTER_OK` confirming successful routing through the verification pipeline.

## Prerequisites

This command will NOT work unless you have:
- Configured A15 device with openroot-live installed
- Tailscale SSH connectivity to specific OptiPlex host
- Ollama running on target with generation model loaded
- Correct SSH keys/config embedded in scripts (installation-specific)

Cloning this repository alone does NOT deploy a working service. The scripts contain installation-specific SSH settings that won't match your environment.

## What Was Actually Verified

At publication time (epoch referenced in git history):
- ✅ Pipeline returned expected response token
- ✅ SSH tunnel established successfully  
- ✅ Ollama backend responded within timeout
- ✅ Verification hash matched expected value

## What Was NOT Verified

- ❌ Continuous uptime guarantee
- ❌ Historical-pod retrieval synchronization
- ❌ Mesh ingestion activation
- ❌ Pod schemas/database contents replacement
- ❌ Full runtime verification (shell repairs passed syntax checks only)
- ❌ Cloud-backed model isolation enforcement (--local-only flag exists but not enforced policy)
- ❌ Raw receipts/forensic dumps/databases included in publication

## Boundaries Explicitly Stated

No raw receipts, forensic dumps, or databases are included in this repository publication. Historical verification artifacts exist separately in maintainer's private archives with OTS anchoring.

Installation-specific SSH settings are currently embedded in scripts as placeholder values. Users must configure for their own environments.

Cloud-backed model names are not explicitly rejected; --local-only must not yet be treated as enforced isolation policy. Future versions should add explicit rejection logic.

## Relationship to Other Documentation

- `README.md`: High-level capability overview + quick verify commands
- `ARCHITECTURE.md`: System design + component interaction diagram
- `ASPIRATIONS.md`: Current status of all development threads
- `docs/OPENROOT_SPEC.md`: Protocol specification details
- `docs/MANUAL_v1.md`: Operational manual for maintainers

## When to Use This Document

Reference this file when:
- Asking "does the live demo actually work?"
- Troubleshooting connection issues with configured devices
- Understanding what was vs wasn't tested at publication time
- Setting expectations for what cloning the repo enables

Do NOT reference this file when:
- Looking for general usage instructions (use README.md)
- Seeking architectural understanding (use ARCHITECTURE.md)
- Checking project status (use ASPIRATIONS.md)
- Requesting deployment assistance (this isn't a deployable service package)

---

*Historical note: This document reflects state at time of writing. For current operational status, consult recent commits and receipts/ directory entries.*
