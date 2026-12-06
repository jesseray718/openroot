#!/usr/bin/env bash
set -euo pipefail
cd /home/jesse/openroot
POD=~/pods/coder_stack
mkdir -p "$POD"/{linux,tailscale,python3,mesh,ethical_hacking,esp32,ideas}
cat > "$POD/README.md" <<MD
# Coder Stack Pod — knowledge map
Each subdir holds manuals + seeds. Sources to fetch online (once, cache here):
- linux/: Lubuntu official docs, tldr-pages, man pages of interest (ss, tc, systemd)
- tailscale/: tailscale KB key articles, tailscaled CLI ref
- python3/: official tutorial, sqlite3 stdlib docs, pipx/PEP668 guidance
- mesh/: Syncthing CLI docs, Reticulum handbook (already vendored in attic!), meshtastic docs
- ethical_hacking/: OWASP cheat sheets, HackTricks TOC (respect license), nmap ref
- esp32/: ESP-IDF getting started, espressif docs PDFs, arduino-esp32 ref
- ideas/: project seeds — contribute freely
Offline rule: no fetch during use; the pod is cache, not a lifeline.
MD
# Seed learn-cells: distilled operative knowledge from tonight receipts
CELL_BODY="Tailscale ops: ssh jesse@100.122.169.43 is optiplex3060. Tailscale SSH may re-authenticate mid-session (browser link check) and survives reconnection. Tunnels: ssh -NT -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -L local:remote. ESP32 note: no tailscaled; use authenticated snapshot pull from tailnet gateway with pinned ed25519 key." python3 bin/corpus_expand_v1.py learn >/dev/null
CELL_BODY="Lubuntu/Linux ops: user jesse on optiplex3060 Ubuntu 24.04. sudo -n works for whitelisted NOPASSWD wrappers only. systemd manages ollama; cron at :07 runs producer. powercap sysfs is root-only; udev rules for powercap need reboot; sudo wrapper is the reliable read path." python3 bin/corpus_expand_v1.py learn >/dev/null
CELL_BODY="ESP32 creation ideas: pathway-replay leaf node (BLAKE3 question-hash match, serve sealed answer, ed25519 verify). Sensor feather: thermistors + flow meter on aerocement cascade, posting sealed telemetry cells. LoRa mesh tidbit-carrier using Reticulum vendor code already in attic/rescue_staging_vendor (0820_Reticulum.py etc)." python3 bin/corpus_expand_v1.py learn >/dev/null
CELL_BODY="Ethical hacking scope for OpenRoot: defensive posture only — attack surface is own tailnet, own repo, own machines. Practices: least privilege (NOPASSWD scoped to single script), secret hygiene (no tokens in git, .gitignore governed), gate everything, verify chains, audit frictions. Offensive practice only on owned lab boxes for learning (nmap localhost, bandit-style wargames offline)." python3 bin/corpus_expand_v1.py learn >/dev/null
echo "[ok] coder pod scaffolded at $POD + 4 seed cells learned"
