#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""make_dossier_v2.py - writes NEW files fts5_bm25_dossier_v2.py and llama_dossier_runner_v2.py
next to the originals (originals untouched; refuses to overwrite). Every replacement is
assert-gated: if the expected text is not found exactly once, nothing is written."""
import hashlib, os, py_compile, re, sys
from pathlib import Path

BIN = Path(os.environ.get("OPENROOT_BIN", str(Path.home() / "openroot/bin")))
D_SRC, R_SRC = BIN / "fts5_bm25_dossier.py", BIN / "llama_dossier_runner.py"
D_DST, R_DST = BIN / "fts5_bm25_dossier_v2.py", BIN / "llama_dossier_runner_v2.py"


def sub1(src, pattern, repl, label, flags=re.M):
    new, n = re.subn(pattern, repl, src, count=0, flags=flags)
    if n != 1:
        sys.exit(f"HELD {label}: expected exactly 1 match, found {n}. Nothing written.")
    return new


def main():
    for p in (D_SRC, R_SRC):
        if not p.is_file():
            sys.exit(f"HELD missing {p}")
    for p in (D_DST, R_DST):
        if p.exists():
            sys.exit(f"HELD {p} exists - refusing to overwrite")
    d = D_SRC.read_text(encoding="utf-8")
    d = sub1(d, r'^(\s*)body_col = "body" if "body" in cols else next\(\(c for c in cols if c not in \("rowid", "tid", "doc_id"\)\), None\)\s*$',
             lambda m: m.group(1) + 'body_col = next((c for c in ("body", "content", "text") if c in cols), None) or next((c for c in cols if c not in ("rowid", "tid", "doc_id", "word")), None)',
             "body_col")
    d = sub1(d, r"^(\s*)q_tok = '\"' \+ term\.replace\('\"', ''\) \+ '\"'\s*$",
             lambda m: m.group(1) + "q_tok = ('word:' if ('word' in cols and body_col != 'word') else '') + '\"' + term.replace('\"', '') + '\"'",
             "q_tok")
    r = R_SRC.read_text(encoding="utf-8")
    r = sub1(r, r"^import fts5_bm25_dossier as dmod\s*$", "import fts5_bm25_dossier_v2 as dmod", "import")
    r = sub1(r, r'^(\s*)q_arg = " "\.join\(sys\.argv\[1:\]\)\.strip\(\) or os\.environ\.get\("QPIPE_QUESTION", ""\)\.strip\(\)\s*$',
             lambda m: (m.group(1) + '_args = sys.argv[1:]\n' + m.group(1) + 'if _args and _args[0] in ("--query", "-q"):\n'
                        + m.group(1) + '    _args = _args[1:]\n' + m.group(1)
                        + 'q_arg = " ".join(_args).strip() or os.environ.get("QPIPE_QUESTION", "").strip()'),
             "q_arg")
    r = sub1(r, r'^(\s*)status = "ANSWERED" if llm_result\["ok"\] and llm_result\["answer"\] else "LLM_ERROR"\s*$',
             lambda m: (m.group(0).rstrip() + '\n' + m.group(1) + 'if status == "ANSWERED" and "insufficient" in (llm_result["answer"] or "").lower():\n'
                        + m.group(1) + '    status = "ABSTAIN_MODEL_INSUFFICIENT"'),
             "status")
    D_DST.write_text(d, encoding="utf-8"); R_DST.write_text(r, encoding="utf-8")
    py_compile.compile(str(D_DST), doraise=True); py_compile.compile(str(R_DST), doraise=True)
    for p in (D_DST, R_DST):
        print("WROTE", p, hashlib.sha256(p.read_bytes()).hexdigest()[:16])
    print("MAKE_DOSSIER_V2_OK")


if __name__ == "__main__":
    main()
