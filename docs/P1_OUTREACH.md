# P1 Physical Validation Outreach Documentation

**Status:** Active recruitment campaign initiated. See [Issue #278](https://github.com/jesseray718/openroot/issues/278).

---

## Why This Exists

The entire digital verification infrastructure exists to serve one ultimate purpose: **enabling independent replication of physical aerocement claims by people outside the maintainer's control boundary.** Without third-party empirical confirmation, all thermal/energy figures remain OPERATOR-ASSERTED hypotheses regardless how sophisticated the hash-chaining infrastructure supports them cryptographically.

This document explains the three-channel recruitment strategy currently active for engaging external participants in P1 physical validation testing.

---

## Target Participant: NightHawkInLight

We're specifically seeking NightHawkInLight (YouTube creator documenting thixotropic open-cell aerocement methodology) because:

### 1. Provenance Anchor Alignment
His documented work matches exactly what we've encoded as provenance anchor in our guide catalog. The file `docs/visual_guides/aerocement_opencell_p1_guide.json` explicitly cites his methodology at line 56 with proper attribution labeling it as "NIGHTHAWKINLIGHT-derived OPERATOR-ASSERTED pending replication."

### 2. Hands-On Expertise Qualification
His experience with critical aeration point control, foam stability window determination, and interconnected porosity achievement makes him uniquely qualified either confirm or falsify the reproducibility claims encoded in our schema. He knows what "stopping too early leaves closed cells" actually looks like versus over-whipping without enough yield causing collapse.

### 3. Zero Obligation Model
Negative findings carry same cryptographic weight as positive ones—both advance collective knowledge equally whether through validation OR refutation. Our counter-case slot enforces this discipline structurally: *"If interconnected porosity claim fails under percolation test (no flow or sealed pores), then material is closed-cell aircrete requiring redesign OR dense skin application before structural use."*

---

## What We Provide

### Complete Reproducible Protocol
```bash
python3 tools/benefit_extractor_v0.py aerocement-opencell-p1 | tee my_experiment_notes.txt
```

Outputs step-by-step instructions including:
- Gel phase preparation (xanthan gum dispersion in alcohol carrier + dish detergent)
- Whip timing/critical aeration point identification
- Cure measurement intervals (24h / 72h / 7d bulk density tracking)
- Permeability test method selection (gravity percolation OR airflow rate)

All fields mapped to structured JSON receipt template format enabling machine-readable submission.

### Structured Receipt Template
File: `receipts/p1_receipt_template.json`

Captures exact measurements needed for reproducibility gate:
```json
{
  "reproducibility_gate": {
    "gel_phase": {"xanthan_gm": null, "alcohol_ml": null, ...},
    "whip_phase": {"mixer_rpm": null, "paddle_geometry": null, ...}
  },
  "cure_measurement": {
    "bulk_density_24h_kg_m3": null,
    "bulk_density_72h_kg_m3": null,
    ...
  },
  "permeability_test": {
    "method": null,
    "coupon_thickness_mm": null,
    ...
  }
}
```

Null fields indicate unfilled values — automated filters exclude these from processing pipelines preventing accidental inclusion of template files as validated data.

### Verification Chain Infrastructure
Once filled receipt hashed into meta-mesh genesis root → creates sealed query record linking empirical result to digital provenance graph → enables anyone (including skeptics) independently re-validate without trusting original operator claim alone.

---

## Three-Channel Recruitment Strategy

### Channel 1: GitHub Issue (Public Permanent Record)
**Created:** https://github.com/jesseray718/openroot/issues/278  
**Purpose:** Establishes transparent invitation record visible to entire community; creates permanent reference point for future participants seeing "external validation was attempted here"  
**Best For:** Skeptics who need public evidence of honest epistemic discipline; searchability when others encounter similar questions later

### Channel 2: Direct Outreach Message (Personal Connection)
**Prepared text:** Shortened 4-sentence version eliminating internal jargon, optimized for busy YouTube maker skim-reading pattern  
**Key elements:**
- Opens with recognition of his specific contribution ("Your open-cell aerocement method cited...")
- Links directly to guide file showing attribution embedded in codebase
- States exact ask upfront (permeability via gravity percolation OR airflow rate + bulk density at time intervals)
- Preserves zero-pressure framing throughout
**Best For:** Increasing probability actual engagement vs passive scroll-past ignoring unfamiliar repo link

### Channel 3: Provisional Draft Receipt (Concrete Artifact Removal of Abstraction Barrier)
**Committed:** `receipts/nighthawk_studio_p1_receipt_PROVISIONAL_DRAFT.json`  
**Pre-populated with:** His node name placeholder + embedded `_instruction` fields showing exactly what each field expects during actual experiment  
**Status marker prevents confusion:** Explicitly marked `"PROVISIONAL_DRAFT_TEMPLATE_ONLY_AWAITING_REAL_MEASUREMENTS_NOT_EMPIRICAL_DATA_YET"`  
**Purpose:** Removes conceptual abstraction barrier entirely—he sees concrete JSON file waiting for real numbers instead of documentation explaining what filled receipt looks like theoretically

---

## Defensive Guard Against Template Confusion

All automated processing scripts must use `tools/receipt_filter.py` before scanning receipts directory preventing unvalidated templates from being mistaken for empirical measurements:

```python
from receipt_filter import filter_receipts

valid_receipts = filter_receipts('receipts/')
for path in valid_receipts:
    process_receipt(path)  # Only processes files passing three-layer validation
```

Three-layer defense mechanism:

1. **Filename pattern check** — Excludes any file containing `PROVISIONAL_DRAFT` or `TEMPLATE_ONLY` markers
2. **Status field detection** — Checks `_status` field for PROVISIONAL/DRAFT/TEMPLATE tokens
3. **Null measurement verification** — Requires filled values in critical fields (`xanthan_gm`, `permeability_test.method`) before considering file validated

Usage example:
```bash
# Scan receipts directory safely
python3 tools/receipt_filter.py receipts/

# Check single file
python3 tools/receipt_filter.py receipts/my_receipt.json
```

Output shows count of validated vs skipped files making status immediately visible.

---

## Quick Start Guide for Potential Participants

```bash
# Clone repository
git clone https://github.com/jesseray718/openroot.git
cd openroot

# View full protocol instructions
python3 tools/benefit_extractor_v0.py aerocement-opencell-p1

# Optionally listen to audio-guided version
python3 tools/audio_guide_player_v0.py aerocement-opencell-p1

# Fill receipt template with your actual measurements
# Edit receipts/p1_receipt_template.json replacing null values with measured data

# Validate your submission integrity
python3 tools/invariant_validator.py receipts/your_filled_receipt.json

# Submit PR against main branch under contributions/<your-name>/submission.jsonl
# Reviewers verify mathematical consistency only—not editorial changes requested
```

No approval workflow bottlenecks slowing organic growth cycles—the architecture enables participation without requiring permission. Just run experiments honestly fill numbers submit pull request maintainers review hash integrity merge if math checks out.

---

## Current Status Tracking

| Milestone | Status | Date | Notes |
|-----------|--------|------|-------|
| Issue #278 created | ✅ Complete | 2026-12-29 | Public permanent record established |
| Outreach message prepared | ✅ Ready | 2026-12-29 | Tightened 4-sentence version eliminated internal jargon |
| Provisional draft receipt committed | ✅ Operational | 2026-12-29 | Pre-populated with target participant node name |
| Receipt filter guard implemented | ✅ Tested | 2026-12-29 | Correctly skips provisional/template files |
| README updated with campaign section | ✅ Documented | 2026-12-29 | Cross-reference links added throughout |
| Awaiting external engagement | ⏳ Pending | — | No response yet expected within reasonable timeline |

**Note:** Foundation remains solid even if participation never occurs. Every future person encountering these guides inherits functional infrastructure ready for immediate contribution without requiring maintainer intervention. Append-only discipline maintained throughout ensures tomorrow's self carries forward momentum without overnight loss continuity guaranteed.

---

## Related Resources

- **[Main README](../README.md)** — Project overview + quick start commands
- **[Guide Catalog](../docs/visual_guides/catalog.json)** — Available build kit registry
- **[P1 Guide Spec](../docs/visual_guides/aerocement_opencell_p1_guide.json)** — Full protocol specification with equipment logging template
- **[Receipt Template](../receipts/p1_receipt_template.json)** — Blank template structure reference
- **[Provisional Draft](../receipts/nighthawk_studio_p1_receipt_PROVISIONAL_DRAFT.json)** — Example pre-filled artifact awaiting real measurements
- **[Issue #278](https://github.com/jesseray718/openroot/issues/278)** — Public discussion thread for recruitment outreach

---

*Maintainer note: This document serves as canonical reference for understanding why/how the P1 physical validation outreach campaign operates. Future contributors may fork/customize schemas while maintaining traceable ancestry back to shared genesis anchor enabling unlimited divergence paths from common foundation.*