#!/usr/bin/env bash
# model_roster_v1.sh — inventory every usable local model + llama.cpp capacity.
# READ-ONLY. Modes: none. Receipt: workareas/model-roster-<UTC>/roster.json
set -euo pipefail
OUT="$HOME/openroot/workareas/model-roster-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$OUT"

python3 - "$OUT" <<'PYEOF'
import json, os, glob, sys, subprocess
from pathlib import Path
out = Path(sys.argv[1])

def size_gb(p): return round(os.path.getsize(p) / 1e9, 2)

# 1) GGUF files anywhere reasonable
ggufs = []
for pat in ("/opt/models/*.gguf", os.path.expanduser("~/models/*.gguf"),
            os.path.expanduser("~/.cache/llama.cpp/*.gguf"),
            os.path.expanduser("/opt/llama.cpp/models/*.gguf")):
    ggufs += [(p, size_gb(p)) for p in glob.glob(pat)]

# 2) Ollama registry
ollama = []
try:
    tags = json.loads(subprocess.check_output(["ollama", "list"], timeout=10).decode())
    lines = tags.strip().splitlines()[1:]
    for l in lines:
        parts = l.split()
        ollama.append({"name": parts[0], "id": parts[1] if len(parts) > 1 else "",
                       "size": parts[2] if len(parts) > 2 else "", "quant": parts[3] if len(parts) > 3 else ""})
except Exception as e:
    ollama = [{"error": str(e)}]

# 3) Memory ceiling
mem = {}
try:
    m = open("/proc/meminfo").read()
    mem["ram_gb"] = round(int(next(x for x in m.splitlines() if x.startswith("MemTotal")).split()[1]) / 1e6, 1)
    mem["available_gb"] = round(int(next(x for x in m.splitlines() if x.startswith("MemAvailable")).split()[1]) / 1e6, 1)
except Exception:
    pass
try:
    gpu = subprocess.check_output(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"], timeout=5).decode().strip()
    mem["gpu"] = gpu
except Exception:
    mem["gpu"] = "none"

r = {"gguf_files": sorted(ggufs, key=lambda x: -x[1]), "ollama_models": ollama, "memory": mem,
     "llama_bin_health": {}}
for ep in ("http://127.0.0.1:8080/health", "http://127.0.0.1:8012/health"):
    try:
        import urllib.request
        urllib.request.urlopen(ep, timeout=2)
        r["llama_bin_health"][ep] = "UP"
    except Exception:
        r["llama_bin_health"][ep] = "DOWN"

(out / "roster.json").write_text(json.dumps(r, indent=2))
print("GGUF_FILES:")
for p, gb in r["gguf_files"]:
    print("  %6.2f GB  %s" % (gb, p))
print("OLLAMA:")
for m in r["ollama_models"]:
    print("  ", m)
print("MEMORY:", mem)
print("LLAMA_ENDPOINTS:", r["llama_bin_health"])
print("RECEIPT=%s/roster.json" % out)
print("ROSTER_COMPLETE")
PYEOF
