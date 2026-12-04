#!/usr/bin/env bash
# milestone_stage_v1.sh — add canon-convergence milestone to README + landing page. MODE=dry default.
set -euo pipefail
cd "$(dirname "$0")/.."
MODE="${MODE:-dry}"
STAMP=$(date -u +%Y-%m-%dT%H:%M:%SZ)
SHA=$(git log --format="%h" -1 origin/main)
ENTRY_README="### 2026-12-04 — Dossier hash canonicalization converged (PR #181, \`${SHA}\`)\n\nAll six dossier-hash sites sealed to one pinned form: blake2b-256 over canonical JSON (sort_keys, compact separators, ensure_ascii=False, self-excluding). Fresh v1/v2 flood runs attest VERDICT=MATCH; pre-fix artifacts mismatch by design (epoch boundary). Basis: measured."
ENTRY_SITE="PR #181 (${SHA}): all dossier-hash sites converged on one pinned rule (blake2b-256, canonical JSON, self-excluding) — live runs attest MATCH across both harvester generations."

echo "[$STAMP] MODE=$MODE target_sha=$SHA"
grep -qi "## Recent Milestones" README.md || { echo "FATAL: no 'Recent milestones' anchor in README.md"; exit 1; }
SITE=$(ls site/index.html site/landing.html index.html 2>/dev/null | head -1 || true)
[ -n "$SITE" ] || { echo "FATAL: no landing page file found"; exit 1; }
echo "LANDING_PAGE=$SITE"

if [ "$MODE" != "live" ]; then
  echo "DRY-RUN OK — anchors verified. Re-run with MODE=live to write."; exit 0
fi

python3 - "$SITE" "$ENTRY_README" "$ENTRY_SITE" <<'PYEOF'
import sys, pathlib, re
site_path = pathlib.Path(sys.argv[1]); readme_entry, site_entry = sys.argv[2], sys.argv[3]

# README: insert after the "Recent milestones" heading
r = pathlib.Path("README.md"); lines = r.read_text().splitlines(keepends=True)
for i, ln in enumerate(lines):
    if "Recent Milestones" in ln:
        lines.insert(i + 1, readme_entry.replace("\\n", "\n") + "\n"); break
r.write_text("".join(lines)); print("README_PATCHED")

# Landing page: insert after the last existing milestone <li> containing "PR #", else warn
txt = site_path.read_text()
lis = list(re.finditer(r"<li>[^<]*PR #[0-9][^<]*</li>", txt))
if lis:
    m = lis[-1]; txt = txt[:m.end()] + f"\n      <li>{site_entry}</li>" + txt[m.end():]
    site_path.write_text(txt); print("SITE_PATCHED")
else:
    print("WARN: no milestone <li> anchor — landing page untouched; paste its list section to Lumo")
PYEOF
grep -n "PR #181" README.md | head -1
echo "STAGED. Now run: bash bin/ship_green_squash_v1.sh"
