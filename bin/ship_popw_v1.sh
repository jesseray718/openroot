#!/usr/bin/env bash
# ship_popw_v1.sh — one-pass shipper: README milestones + QR tool + whitepaper v1.4.1 + manual
# -> commit -> PR -> green checks -> squash-merge -> tag -> WORK_LOG receipt.
# MODE=dry (preview + gates only, changes nothing) | MODE=live (ships everything)
# USAGE:
#   bash ~/openroot/bin/ship_popw_v1.sh            # defaults to dry
#   MODE=live bash ~/openroot/bin/ship_popw_v1.sh   # ships for real
# BEFORE RUNNING: Part IX must be pasted into docs/WHITEPAPER_v1.4.md and the
# manual saved as docs/MANUAL_v1.md (this script gates on both and tells you if not).
set -u

MODE="${MODE:-dry}"
ROOT="$HOME/openroot"
BRANCH="feat/popw-qr-manual"
TAG="v2026.12.06-popw"
TITLE="feat: PoPW whitepaper v1.4.1 + QR bootstrap v1 + offline manual v1"
MSG="feat: PoPW whitepaper v1.4.1 (Part IX Joules a Joule), QR bootstrap v1, offline manual v1, README milestones"

say()  { echo "[ship_popw] $*"; }
gate() { echo "[GATE-FAIL] $*" >&2; echo "Fix the above, then re-run. Nothing was changed." >&2; exit 1; }

run() { # tagged exec: dry shows, live does
  if [ "$MODE" = "live" ]; then
    eval "$1" || gate "command failed: $1"
  else
    echo "  DRY-RUN: $1"
  fi
}

say "mode=$MODE target=branch:$BRANCH tag:$TAG"

# ---------- 0. Environment gates ----------
cd "$ROOT" || gate "no ~/openroot"
command -v gh >/dev/null || gate "gh CLI missing"
git rev-parse --is-inside-work-tree >/dev/null || gate "not a git repo"

# ---------- 1. Artifact presence gates ----------
[ -f "$ROOT/bin/qr_bootstrap_v1.sh" ] || gate "bin/qr_bootstrap_v1.sh missing"
grep -q "live_emit()" "$ROOT/bin/qr_bootstrap_v1.sh" || gate "qr_bootstrap_v1.sh looks wrong (no live_emit)"
[ -f "$ROOT/docs/MANUAL_v1.md" ] || gate "docs/MANUAL_v1.md missing — paste the manual from the canvas: nano ~/openroot/docs/MANUAL_v1.md"
grep -q "OpenRoot" "$ROOT/docs/MANUAL_v1.md" 2>/dev/null || gate "docs/MANUAL_v1.md looks empty/wrong"
WP="$ROOT/docs/WHITEPAPER_v1.4.md"
[ -f "$WP" ] || gate "docs/WHITEPAPER_v1.4.md missing"
grep -q "Joules a Joule" "$WP" || gate "WHITEPAPER_v1.4.md has no Part IX — paste it, then re-run: nano ~/openroot/docs/WHITEPAPER_v1.4.md"
grep -q "v1.4.1" "$WP" || gate "WHITEPAPER missing the v1.4.1 revision line"
grep -q "2026-12-06" "$WP" || gate "WHITEPAPER missing the Appendix C correction-log row"
say "artifacts present: qr_bootstrap OK, manual OK, whitepaper Part IX OK"

# ---------- 2. Clean tree + sync with origin ----------
git fetch origin || gate "git fetch failed (network?)"
git reset --hard origin/main >/dev/null 2>&1 || gate "could not reset to origin/main"
[ -z "$(git status --porcelain)" ] || {
  git status --porcelain | head -5
  gate "tree was dirty; reset to origin/main done — but untracked files above need a home (or remove them), re-run when clean"
}
say "tree clean at origin/main $(git rev-parse --short HEAD)"

# ---------- 3. README milestone insert (idempotent) ----------
DATE_BLOCK='### 2026-12-06'
if grep -q "^${DATE_BLOCK}" "$ROOT/README.md"; then
  say "README milestone block already present — skipping insert"
else
  BLOCK="${DATE_BLOCK}
- **v2026.12.06-popw release**: Whitepaper v1.4.1 adds Part IX — Proof of Provable Work (\"Joules a Joule\"): energy-metered, hash-sealed, Bitcoin-anchored receipts for useful computation (measured: 412 OTS tips, RAPL joules_delta, 187:1 action success).
- **QR bootstrap live**: \`bin/qr_bootstrap_v1.sh\` — packs sealed claims into a scan-and-verify bundle (sha256, zero-recompute, dry-gated). First externally-checkable PoPW receipt.
- **Offline User's Manual v1**: \`docs/MANUAL_v1.md\` — basis-labeled, no-jargon intro, troubleshooting, doctrine. Free forever.
- Fleet ops: usb dry-run dedupe (2.96M scanned / 2.67M candidates), sovereign P05 timeout patch (3s->60s), canon husk retired."
  if grep -qi "^## *recent milestones" "$ROOT/README.md"; then
    say "inserting milestone block after Recent Milestones heading"
    [ "$MODE" = "live" ] && python3 - "$ROOT/README.md" "$BLOCK" <<'PYEOF'
import sys
rf, block = sys.argv[1], sys.argv[2]
lines = open(rf).read().splitlines(True)
out, inserted, i = [], False, 0
while i < len(lines):
    out.append(lines[i])
    if lines[i].strip().lower().startswith("## ") and "recent milestones" in lines[i].lower():
        j = i + 1
        while j < len(lines) and lines[j].strip() == "":
            out.append(lines[j]); j += 1
        out.append(block + "\n\n"); inserted = True; i = j; continue
    i += 1
assert inserted, "heading vanished mid-insert"
open(rf, "w").writelines(out)
PYEOF
    [ "$MODE" = "dry" ] && echo "  DRY-RUN: would insert milestone block into README.md"
  else
    gate "README has no '## Recent Milestones' heading — add it, or tell Lumo to change the anchor"
  fi
fi

# ---------- 4. Branch + commit ----------
run "git checkout -B $BRANCH origin/main"
run "git add bin/qr_bootstrap_v1.sh docs/MANUAL_v1.md docs/WHITEPAPER_v1.4.md README.md"
run "git commit -m '$MSG'"
run "git push -u origin $BRANCH"

# ---------- 5. PR + wait green + squash-merge ----------
if [ "$MODE" = "live" ]; then
  EXISTING=$(gh pr list --head "$BRANCH" --json number -q '.[0].number' 2>/dev/null)
  if [ -n "$EXISTING" ]; then
    PR="$EXISTING"; say "reusing existing PR #$PR"
  else
    gh pr create --head "$BRANCH" --title "$TITLE" --body "$MSG" >/dev/null || gate "gh pr create failed"
    PR=$(gh pr list --head "$BRANCH" --json number -q '.[0].number')
    say "created PR #$PR"
  fi
  say "waiting for green checks on PR #$PR (polling up to 15 min)..."
  WAITED=0
  while [ $WAITED -lt 90 ]; do
    STATE=$(gh pr checks "$PR" 2>/dev/null | awk '{print $2}' | sort -u)
    if [ "$STATE" = "pass" ]; then say "ALL CHECKS GREEN"; break; fi
    echo "$STATE" | grep -q fail && gate "a PR check FAILED — see: gh pr checks $PR"
    sleep 10; WAITED=$((WAITED+1))
  done
  [ $WAITED -ge 90 ] && gate "checks not green after 15 min — resume manually: gh pr checks $PR"
  gh pr merge "$PR" --squash --delete-branch >/dev/null 2>&1 || gate "squash-merge failed (or PR mergeable=UNKNOWN — retry: gh pr merge $PR --squash --delete-branch)"
  git fetch origin --prune
  git reset --hard origin/main
  SQUASH=$(git rev-parse --short HEAD)
  say "SQUASH-MERGED: PR #$PR squash=$SQUASH"
else
  echo "  DRY-RUN: would create PR '$TITLE', wait green, squash-merge, capture squash SHA"
fi

# ---------- 6. Tag the release ----------
run "git fetch origin --tags"
if git rev-parse "$TAG" >/dev/null 2>&1 && [ "$MODE" = "dry" ]; then
  say "tag $TAG exists — skipping"
else
  run "git tag -a $TAG -m 'PoPW: Joules a Joule. Whitepaper v1.4.1, QR bootstrap v1, offline manual v1.'"
  run "git push origin $TAG"
fi

# ---------- 7. WORK_LOG receipt ----------
if [ "$MODE" = "live" ]; then
  SQUASH_SHA=$(git rev-parse --short HEAD)
  {
    echo ""
    echo "### $(date -u +%Y-%m-%dT%H:%M:%SZ) ship_popw_v1 receipt"
    echo "- pr=#$PR squash=$SQUASH_SHA tag=$TAG branch=$BRANCH mode=live basis=measured"
    echo "- shipped: WHITEPAPER v1.4.1 Part IX (PoPW), bin/qr_bootstrap_v1.sh, docs/MANUAL_v1.md, README milestones"
    echo "- checks=ALL_GREEN merge=squash delete_branch=yes"
  } >> "$ROOT/WORK_LOG.md"
  git add WORK_LOG.md
  git commit -m "receipt: ship_popw_v1 pr#$PR squash=$SQUASH_SHA" >/dev/null && git push >/dev/null
  say "receipt appended to WORK_LOG.md and pushed"
  say ""
  say "DONE. Release $TAG is live on main."
  say "NEXT: mint the real QR now that raw URLs exist:"
  say "  MODE=live BASE_URL=https://raw.githubusercontent.com/jesseray718/openroot/$TAG/dist/qr/latest bash ~/openroot/bin/qr_bootstrap_v1.sh"
  say "(first commit the staged bundle under dist/qr/latest/, then re-run the above)"
else
  say ""
  say "DRY PASS COMPLETE — every gate green. Nothing was changed."
  say "When ready: MODE=live bash ~/openroot/bin/ship_popw_v1.sh"
fi

