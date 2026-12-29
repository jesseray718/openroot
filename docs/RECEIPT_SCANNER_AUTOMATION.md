# OpenRoot Receipt Scanner Automation

## Overview

Automated periodic scanning workflow detecting new filled receipts entering the `receipts/` directory, triggering integrity verification, and preparing for maintainer review.

**Status:** Infrastructure ready; deployment requires systemd installation on target host.

---

## Components

### 1. Receipt Scanner Script
**File:** `tools/receipt_scanner_cronjob.py`  
**Function:** Scans receipts directory, applies three-layer filter validation, recomputes hashes for candidate files, reports validated vs invalid status with specific error messages citing which fields are unfilled or inconsistent.

**Usage:**
```bash
# Manual test scan (no side effects)
python3 tools/receipt_scanner_cronjob.py --test-scan

# Scheduled scan (same logic, invoked by timer/cron)
python3 tools/receipt_scanner_cronjob.py --scan
```

**Output format:**
```
RECEIPT SCANNER — PERIODIC AUTOMATED CHECK
Timestamp: 2026-12-29T13:42:00+00:00
Filter output: Receipt scan: X validated, Y skipped (provisional/template)

Total receipt JSON files found: N
Provisional/template files skipped: M
Candidate files for integrity check: K

[VALID]: filename.json
   Body hash: abc123...

[INVALID]: template.json
   * reproducibility_gate.gel_phase.xanthan_gm is null/unfilled
   * permeability_test.method not specified

SCAN COMPLETE: V validated, I invalid out of C candidates
```

### 2. Systemd Service Unit
**File:** `systemd/openroot-receipt-scanner.service`  
**Purpose:** Defines the one-shot service execution when triggered by timer. Runs as user `jesse` from working directory `/home/jesse/openroot`. Outputs captured to journal for audit trail.

**Installation:**
```bash
sudo cp systemd/openroot-receipt-scanner.service /etc/systemd/system/
sudo systemctl daemon-reload
```

### 3. Systemd Timer Unit
**File:** `systemd/openroot-receipt-scanner.timer`  
**Purpose:** Triggers service daily with randomized delay (up to 1 hour spread across multiple hosts if deployed at scale). Persistent=true ensures missed runs catch up after reboot.

**Installation:**
```bash
sudo cp systemd/openroot-receipt-scanner.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable openroot-receipt-scanner.timer
sudo systemctl start openroot-receipt-scanner.timer
```

**Verify active:**
```bash
systemctl list-timers | grep receipt-scanner
# Should show next elapsed time + last trigger timestamp
```

---

## Validation Logic

The scanner applies these checks in order:

### Layer 1: Filter Tool Integration
Calls `tools/receipt_filter.py` first to exclude provisional/template files before any processing occurs. This prevents wasted computation on obviously incomplete artifacts.

### Layer 2: Schema Presence Check
Verifies required `schema` field exists in each candidate receipt JSON object.

### Layer 3: Guide ID Recognition
Confirms `guide_id` matches known guide identifiers (`aerocement-opencell-p1`, `aerocement-sand-extended-p1`). Unknown IDs flagged as errors requiring investigation.

### Layer 4: Critical Field Completeness
Requires non-null values in two critical measurement fields:
- `reproducibility_gate.gel_phase.xanthan_gm` — Must have actual mass value recorded
- `permeability_test.method` — Must specify gravity_percolation OR airflow_rate method choice

Null/unfilled values treated as incomplete submissions warranting rejection rather than false-positive validation.

### Layer 5: Hash Computation Preview
For valid receipts, computes canonical body hash excluding `_status` and `_instruction` metadata fields. Provides preview hash showing what final sealed record would look like post-submission approval.

---

## Workflow Integration

### Current State (Manual Review Required)
Scanner outputs report listing all candidate files with their validation status. Maintainer manually reviews results, decides whether to proceed with PR merge based on:
1. Mathematical consistency of filled measurements
2. Physical plausibility against material science constraints
3. Cross-reference with original experiment documentation if available

No automated PR creation implemented yet—intentionally deferred until real external participant engagement generates sufficient volume to justify automation overhead versus manual review effort tradeoff evaluation.

### Future Enhancement Path (Auto-PR Creation)
Once external participation reaches critical mass threshold (>5 submissions per week), could add GitHub API integration automatically creating draft PRs with:
- Title format: `"contribution: P1 validation result from <node-name>"`
- Body containing validation summary table showing checked fields + computed hashes
- Label assignment: `validation,p1,automated-check-passed`
- Assignee set to maintainer account for human review gate

This keeps mathematical consistency checking fully automated while preserving epistemic discipline boundary—human judgment still required for physical plausibility assessment beyond pure hash arithmetic verification capability.

---

## Maintenance Notes

### Adding New Guide Types
When adding new build kit guides (e.g., solar thermal collector variant, wind turbine blade composite), update the `valid_guide_ids` list in `receipt_scanner_cronjob.py` line ~47 to include new guide identifier strings. Without this update, scanner will flag valid submissions using unrecognized guide_ids as errors incorrectly rejecting legitimate contributions.

### Modifying Validation Criteria
If physical testing methodology evolves requiring additional mandatory fields (e.g., ambient temperature recording, humidity percentage tracking), add corresponding checks in `validate_receipt_integrity()` function following existing pattern: extract field value from parsed JSON data, compare against expected presence/non-null condition, append descriptive error message to errors list upon failure condition met.

### Debugging False Positives/Negatives
Run manual test scan frequently during development iterations verifying filter tool integration remains synchronized with latest changes to receipt_schema_version specification documents. Any divergence between scanner expectations and actual submitted file structures produces misleading validation reports confusing maintainers interpreting output signals indicating system health state accurately.

---

## Related Documentation

- **[Main README](../README.md)** — Project overview + quick start commands
- **[ARCHITECTURE.md](../ARCHITECTURE.md)** — Component interaction diagrams + design principles
- **[P1 Outreach Doc](../docs/P1_OUTREACH.md)** — External recruitment campaign details
- **[Receipt Filter Tool](../tools/receipt_filter.py)** — Three-layer defense mechanism source code
- **[Guide Catalog](../docs/visual_guides/catalog.json)** — Available build kit registry mapping

---

*Maintainer note: This automation infrastructure exists supporting future scalability ensuring new submissions get verified consistently regardless when they arrive reducing manual review bottleneck overhead while preserving epistemic discipline boundaries between measured and hypothesized claims throughout all processing stages.*