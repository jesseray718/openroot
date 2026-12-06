#!/usr/bin/env python3
"""
Safe Key Discovery, Generation & Restricted-Permission Storage Helper.
- Discovers existing env/file credentials without printing secret values.
- Generates local SSH/signing/vault keys when requested.
- Stores key assignments in ~/.config/openroot/keys.env with 0600 permissions.
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from typing import Dict, List


VAULT_DIR = Path.home() / ".config" / "openroot"
KEYS_ENV_PATH = VAULT_DIR / "keys.env"
SSH_KEY_PATH = Path.home() / ".ssh" / "openroot_ed25519"


def ensure_strict_perms(path: Path, is_dir: bool) -> None:
    mode = 0o700 if is_dir else 0o600
    os.chmod(path, mode)
    actual = stat.S_IMODE(path.stat().st_mode)
    if actual != mode:
        raise RuntimeError(f"Permission mismatch on {path}: expected {oct(mode)}, got {oct(actual)}")


def load_existing_env_file(path: Path) -> Dict[str, str]:
    found: Dict[str, str] = {}
    if not path.exists():
        return found
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k:
            found[k] = v
    return found


def discover_keys(vault_map: Dict[str, str]) -> Dict[str, bool]:
    names = ["OPENROUTER_API_KEY", "HF_TOKEN", "OPENAI_API_KEY", "OPENROOT_VAULT_KEY"]
    status: Dict[str, bool] = {}
    for name in names:
        env_val = os.environ.get(name, "").strip()
        vault_val = vault_map.get(name, "").strip()
        status[name] = bool(env_val or vault_val)
    status["ssh_openroot_ed25519_pub"] = Path(str(SSH_KEY_PATH) + ".pub").exists()
    status["ssh_openroot_ed25519_priv"] = SSH_KEY_PATH.exists()
    return status


def generate_ssh_key_if_needed(rotate: bool) -> Dict[str, str]:
    ssh_dir = SSH_KEY_PATH.parent
    ssh_dir.mkdir(parents=True, exist_ok=True)
    ensure_strict_perms(ssh_dir, is_dir=True)

    if SSH_KEY_PATH.exists() and not rotate:
        return {"ssh_key": str(SSH_KEY_PATH), "status": "already_present"}

    if shutil.which("ssh-keygen") is None:
        return {"ssh_key": str(SSH_KEY_PATH), "status": "ssh-keygen_missing"}

    if SSH_KEY_PATH.exists() and rotate:
        SSH_KEY_PATH.unlink()
        pub = Path(str(SSH_KEY_PATH) + ".pub")
        if pub.exists():
            pub.unlink()

    cmd = [
        "ssh-keygen",
        "-t",
        "ed25519",
        "-N",
        "",
        "-C",
        "openroot-node-key",
        "-f",
        str(SSH_KEY_PATH),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ensure_strict_perms(SSH_KEY_PATH, is_dir=False)
    return {"ssh_key": str(SSH_KEY_PATH), "status": "generated"}


def main() -> int:
    p = argparse.ArgumentParser(description="Discover, generate, and safely store keys")
    p.add_argument("--set-openrouter-key", default="", help="Store OPENROUTER_API_KEY in 0600 keys.env")
    p.add_argument("--gen-ssh", action="store_true", help="Generate ~/.ssh/openroot_ed25519 if absent")
    p.add_argument("--gen-vault-key", action="store_true", help="Generate random hex OPENROOT_VAULT_KEY if absent")
    p.add_argument("--rotate", action="store_true", help="Allow overwriting existing generated keys")
    args = p.parse_args()

    VAULT_DIR.mkdir(parents=True, exist_ok=True)
    ensure_strict_perms(VAULT_DIR, is_dir=True)

    vault_data = load_existing_env_file(KEYS_ENV_PATH)

    # Carry forward non-empty environment keys if not already stored
    for k in ("OPENROUTER_API_KEY", "HF_TOKEN", "OPENAI_API_KEY"):
        env_v = os.environ.get(k, "").strip()
        if env_v and (k not in vault_data or args.rotate):
            vault_data[k] = env_v

    if args.set_openrouter_key.strip():
        vault_data["OPENROUTER_API_KEY"] = args.set_openrouter_key.strip()

    if args.gen_vault_key and ("OPENROOT_VAULT_KEY" not in vault_data or args.rotate):
        vault_data["OPENROOT_VAULT_KEY"] = secrets.token_hex(32)

    ssh_info: Dict[str, str] | None = None
    if args.gen_ssh:
        ssh_info = generate_ssh_key_if_needed(rotate=args.rotate)

    lines: List[str] = [
        "# Openroot restricted key vault (permissions: 0600) — never commit to git",
    ]
    for k in sorted(vault_data.keys()):
        val = vault_data[k].replace('"', '\\"')
        lines.append(f'export {k}="{val}"')

    tmp_path = KEYS_ENV_PATH.with_suffix(".tmp")
    tmp_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.replace(tmp_path, KEYS_ENV_PATH)
    ensure_strict_perms(KEYS_ENV_PATH, is_dir=False)

    discovered = discover_keys(vault_data)
    report = {
        "vault_file": str(KEYS_ENV_PATH),
        "permissions": "0600",
        "discovered_presence_only": discovered,
        "ssh_result": ssh_info,
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
