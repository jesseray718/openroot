# Start Here — Newcomer Guide

Welcome to OpenRoot. This guide gets you from zero to verified understanding in under 10 minutes.

## What Is This?

OpenRoot is a **verification infrastructure** that lets constrained devices (phones, edge nodes) check whether AI-generated outputs were tampered with, reordered, or silently modified—all without re-running expensive computation.

Think of it like this: Someone runs an AI model on a powerful computer. They seal their output with cryptographic hashes. Your phone can verify those hashes in microseconds without needing the AI model itself. If anything changed after sealing, verification fails.

## Why Should You Care?

Most AI systems force you to either:
1. Trust that the output wasn't tampered with (risky)
2. Re-run the entire inference process to check (expensive)

OpenRoot solves both problems through asymmetric verification: cheap devices trust expensive devices' work products without trusting the devices themselves.

## Quick Test (Works Right Now)

If you have Python 3 installed:

```bash
# Clone the repo
git clone https://github.com/jesseray718/openroot.git
cd openroot

# Run the verification tests
python3 scripts/check_tracked_chains.py
PYTHONPATH=. python3 -m unittest discover -s tests -p "test_pathway_verifier.py" -v
```

Expected output: All checks pass, hashes verify, no errors.

If any test fails, open an Issue with the exact error message. That's genuinely useful feedback.

## Where to Go Next

### For Developers Interested in Verification Tech
→ Read `ARCHITECTURE.md` for system overview  
→ Study `docs/OPENROOT_SPEC.md` for protocol details  
→ Explore `bin/query_pipeline.py` for query interface examples

### For Researchers wanting to validate claims
→ Check `ASPIRATIONS.md` Tier 3 for falsifiable predictions  
→ Review `docs/CLAIMS_TABLE.md` for evidence boundaries  
→ Run P1-P5 experiments (see README.md section "Falsifiable Predictions")

### For Builders wanting to construct physical systems
→ See `receipts/` for design documentation (shelters, vehicles, mesh web)  
→ Note: All physical claims marked as hypothesis_pending_bench until measured  
→ Parametric CAD models available in /tmp/ (ephemeral—request persistent copies via Issue)

### For Contributors looking to help
→ Good first issues labeled in GitHub Issues tab  
→ Code licensed GPL-3.0; docs moving toward CC-BY-SA-4.0  
→ Negative results valued equally to positive ones  
→ Disproving weak assumptions moves commons forward just as fast as confirming strong ones

## Current State Snapshot (December 2026)

| Capability | Status | How to Verify |
|------------|--------|---------------|
| Hash-chain verification | ✓ Operational | Run quick test above |
| FTS5 knowledge hub | ✓ Operational | 68K docs indexed, cross-domain queries working |
| Cross-device replay | ✓ Confirmed | Documented in receipts/ |
| Physical aerocement performance | ? Hypothesis | Awaiting P1-P5 measurements |
| Economic regeneration models | ? Estimate | Directional guidance only |
| Third-party adoption | ✗ Minimal | Only maintainer devices currently |

## Honest Limitations

This project does NOT currently demonstrate:
- Widespread adoption beyond the maintainer
- Independent reproduction by external parties  
- Validated physical aerocement performance
- Proven wealth-regeneration economics at scale

What it DOES demonstrate:
- Working asymmetric verification on cheap hardware
- Measurable hash-chain integrity
- Honest epistemic boundaries between measured and hypothesized
- Functional semantic schema enabling cross-domain knowledge queries

That's real, meaningful work. It doesn't need apocalyptic framing to matter.

## Getting Help

- **Found a bug?** Open an Issue with reproduction steps
- **Have a question?** Open a Discussion or Issue
- **Want to contribute?** Check GOOD_FIRST_ISSUES.md or ASPIRATIONS.md for openings
- **Want to collaborate physically?** Contact maintainer regarding P1 experiment participation

## License & Attribution

Code: GPL-3.0  
Documentation: Moving toward CC-BY-SA-4.0 compatibility  
Maintainer: Jesse Ray McMillen (GitHub: jesseray718)

Built openly, verified locally, shared freely.

---

*Start here, explore deeper, challenge assumptions, publish results.*  
*The Dark Ages end when we build to survive AND thrive—with honest verification of what actually works.*
