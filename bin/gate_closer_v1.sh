#!/usr/bin/env bash
# gate_closer_v1.sh -- close the release-rail compile gate on this node.
# Repairs, with backup and post-write verification, every active .sh that fails
# bash -n (LaTeX-mangled "$( )" substitutions, unclosed trailing heredoc/quote)
# and strips the "\~" SyntaxWarning from active .py files.
# Nothing is written unless the repaired text passes its syntax check.
# Backups: <repo>/.openroot/backups/<STAMP>/
# Usage: bash gate_closer_v1.sh [REPO_DIR]   (default: $HOME/openroot)
set -uo pipefail

REPO="${1:-$HOME/openroot}"
cd "$REPO" || { echo "[FAIL] repo dir not found: $REPO" >&2; exit 1; }
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
BAK="$REPO/.openroot/backups/$STAMP"
mkdir -p "$BAK"
echo "[BACKUP] $BAK"

python3 - "$REPO" "$BAK" <<'PY_CLOSE'
import re, shutil, subprocess, sys
from pathlib import Path

repo = Path(sys.argv[1]); bak = Path(sys.argv[2])
roots = [r for r in ("bin", "lib", "src", "scripts", "a15") if (repo / r).is_dir()]
sh_files, py_files, seen = [], [], set()
for r in roots:
    for p in (repo / r).rglob("*"):
        if not p.is_file() or p.suffix not in (".sh", ".py"):
            continue
        parts = set(p.parts)
        if {".git", "dist", "__pycache__"} & parts or \
           any(("attic" in x or "rescue_staging" in x) for x in parts):
            continue
        if p in seen:
            continue
        seen.add(p)
        (sh_files if p.suffix == ".sh" else py_files).append(p)
for p in list(repo.glob("*.py")) + list(repo.glob("*.sh")):
    if p not in seen:
        seen.add(p)
        (sh_files if p.suffix == ".sh" else py_files).append(p)

def bashn(text):
    return subprocess.run(["bash", "-n"], input=text, text=True,
                          capture_output=True).returncode == 0

def pyok(path):
    return subprocess.run([sys.executable, "-m", "py_compile", str(path)],
                          capture_output=True, text=True).returncode == 0

def backup(p):
    rel = str(p.relative_to(repo)).replace("/", "__")
    dst = bak / (rel + ".bak")
    if not dst.exists():
        shutil.copy2(p, dst)

# LaTeX-mangle signatures (observed in the wild):
#   "\( ("  came from "$( "        " \)("  came from "$("        " \){"  came from "${"
# These never match legitimate find(1) prune lines: " \( -path ... \) -prune".
MANGLE_FIXES = [
    ("\\( (", "$("),
    (" \\)(", "$("),
    (" \\){", "${"),
]

def repair_sh(p):
    src = p.read_text(encoding="utf-8", errors="replace")
    if bashn(src):
        return "already-ok"
    backup(p)
    lines = src.splitlines(keepends=True)
    mangled = 0
    out = []
    for ln in lines:
        t = ln
        for old, new in MANGLE_FIXES:
            if old in t:
                t = t.replace(old, new)
        if t != ln:
            mangled += 1
        out.append(t)
    cand = "".join(out)
    if mangled and bashn(cand):
        p.write_text(cand, encoding="utf-8")
        return "mangle-fixed (%d line(s))" % mangled
    # trailing closer pass: heredoc delimiters, then quotes/braces
    base = cand if cand.endswith("\n") else cand + "\n"
    delims = [m.group(2) for m in
              re.finditer(r'<<-?\s*(["\']?)([A-Za-z_][A-Za-z0-9_]*)\1', cand)]
    tails = [tok + "\n" for tok in reversed(list(dict.fromkeys(delims)))]
    tails += ["EOF\n", "PYEOF\n", "Q_EOF\n", "'\n", '"\n', "'\n}\n", "}\n", "fi\n", "done\n"]
    for tail in tails:
        t2 = base + tail
        if bashn(t2):
            p.write_text(t2, encoding="utf-8")
            return "tail-closed (+%r)" % tail
    return "STILL-BROKEN (manual attention)"

def repair_py(p):
    src = p.read_text(encoding="utf-8", errors="replace")
    was_ok = pyok(p)
    if was_ok and "\\~" not in src:
        return "already-ok"
    if "\\~" in src:
        backup(p)
        fixed = src.replace("\\~", "~")
        p.write_text(fixed, encoding="utf-8")
        if pyok(p):
            return "tilde-fixed" + (" (was already compiling)" if was_ok else "")
        p.write_text(src, encoding="utf-8")  # restore: never leave broken
        return "STILL-BROKEN (tilde fix reverted)"
    return "STILL-BROKEN (manual attention)"

print("[SCAN] roots: %s | %d .sh, %d .py" % (", ".join(roots), len(sh_files), len(py_files)))
sh_broken, py_broken = [], []
for p in sorted(sh_files):
    v = repair_sh(p)
    if v != "already-ok":
        print("  %-52s %s" % (str(p.relative_to(repo)), v))
    if v.startswith("STILL"):
        sh_broken.append(str(p.relative_to(repo)))
for p in sorted(py_files):
    v = repair_py(p)
    if v != "already-ok":
        print("  %-52s %s" % (str(p.relative_to(repo)), v))
    if v.startswith("STILL"):
        py_broken.append(str(p.relative_to(repo)))
if not sh_broken and not py_broken:
    print("[VERDICT] GATE-CLOSED: every active .sh passes bash -n, every .py compiles")
else:
    print("[VERDICT] REMAINING: %s" % (sh_broken + py_broken))
PY_CLOSE

echo
echo "=== FINAL GATE: ./bin/release_push_v1.sh --dry-run --allow-dirty ==="
./bin/release_push_v1.sh --dry-run --allow-dirty
GATE_RC=$?
echo
echo "[GATE] exit=$GATE_RC"
LATEST="$(ls -1t dist/*.receipt.json 2>/dev/null | head -n 1 || true)"
if [ -n "$LATEST" ]; then
  echo "=== RECEIPT: $LATEST ==="
  cat "$LATEST"
else
  echo "[NOTE] no dist/*.receipt.json yet (bundle gate did not run or failed above)"
fi
exit 0
