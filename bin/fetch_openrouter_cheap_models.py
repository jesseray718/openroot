#!/usr/bin/env python3
"""
Fetches live free and lowest-cost models from OpenRouter's /api/v1/models endpoint,
ranks them by cost (free first, then lowest combined prompt+completion price),
and writes a clean model list + vault snippet without echoing secret keys.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Tuple


MODELS_URL = "https://openrouter.ai/api/v1/models"
VAULT_ENV = Path.home() / ".config" / "openroot" / "keys.env"
OUT_JSON = Path.home() / "openroot" / "state" / "openrouter" / "cheap_models_live.json"


def load_key_if_present() -> str:
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if key:
        return key
    if VAULT_ENV.exists():
        for line in VAULT_ENV.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if s.startswith("export OPENROUTER_API_KEY=") or s.startswith("OPENROUTER_API_KEY="):
                _, val = s.split("=", 1)
                val = val.strip().strip('"').strip("'")
                if val:
                    return val
    return ""


def parse_price(val: Any) -> float:
    try:
        return float(val)
    except (TypeError, ValueError):
        return 1e9


def fetch_models(api_key: str, timeout: int = 20) -> List[Dict[str, Any]]:
    headers = {"Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(MODELS_URL, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8", errors="replace"))
    data = payload.get("data")
    return data if isinstance(data, list) else []


def rank_models(models: List[Dict[str, Any]], top_n: int = 10) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    free_list: List[Dict[str, Any]] = []
    paid_list: List[Dict[str, Any]] = []

    for m in models:
        mid = str(m.get("id") or "").strip()
        if not mid:
            continue
        pricing = m.get("pricing") or {}
        p_in = parse_price(pricing.get("prompt"))
        p_out = parse_price(pricing.get("completion"))
        ctx = int(m.get("context_length") or 0)
        entry = {
            "id": mid,
            "name": m.get("name") or mid,
            "context_length": ctx,
            "prompt_per_token": p_in,
            "completion_per_token": p_out,
            "combined_per_1m_usd": round((p_in + p_out) * 1_000_000.0, 6),
        }
        if 0.0 <= p_in <= 0.0 and 0.0 <= p_out <= 0.0:
            free_list.append(entry)
        elif p_in >= 0.0 and p_out >= 0.0 and p_in < 1e8 and p_out < 1e8:
            paid_list.append(entry)

    free_list.sort(key=lambda x: (-x["context_length"], x["id"]))
    paid_list.sort(key=lambda x: (x["combined_per_1m_usd"], -x["context_length"], x["id"]))
    return free_list[:top_n], paid_list[:top_n]


def update_vault_models(chain_ids: List[str]) -> None:
    if not chain_ids:
        return
    VAULT_ENV.parent.mkdir(parents=True, exist_ok=True)
    existing_lines: List[str] = []
    if VAULT_ENV.exists():
        existing_lines = [
            ln for ln in VAULT_ENV.read_text(encoding="utf-8").splitlines()
            if not ln.strip().startswith("export OPENROUTER_MODEL_CHAIN=")
            and not ln.strip().startswith("OPENROUTER_MODEL_CHAIN=")
        ]
    joined = ",".join(chain_ids)
    existing_lines.append(f'export OPENROUTER_MODEL_CHAIN="{joined}"')
    tmp = VAULT_ENV.with_suffix(".tmp")
    tmp.write_text("\n".join(existing_lines).rstrip() + "\n", encoding="utf-8")
    os.replace(tmp, VAULT_ENV)
    os.chmod(VAULT_ENV, 0o600)


def main() -> int:
    p = argparse.ArgumentParser(description="Fetch live free and cheapest OpenRouter models")
    p.add_argument("--top", type=int, default=8, help="Number of free and cheapest paid models to keep")
    args = p.parse_args()

    api_key = load_key_if_present()
    try:
        models = fetch_models(api_key=api_key)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace") if e.fp else ""
        print(json.dumps({"ok": False, "error": f"HTTP {e.code}: {body[:300]}"}))
        return 1
    except Exception as e:
        print(json.dumps({"ok": False, "error": str(e)}))
        return 1

    free_top, paid_top = rank_models(models, top_n=max(1, args.top))
    # Build a practical low-cost chain: openrouter/free router first, then top free & cheapest paid IDs
    chain = ["openrouter/free"] + [x["id"] for x in free_top[:3]] + [x["id"] for x in paid_top[:3]]
    # Deduplicate preserving order
    dedup_chain: List[str] = []
    for cid in chain:
        if cid not in dedup_chain:
            dedup_chain.append(cid)

    update_vault_models(dedup_chain)

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    result = {
        "ok": True,
        "total_models_scanned": len(models),
        "free_models_top": free_top,
        "cheapest_paid_models_top": paid_top,
        "recommended_chain": dedup_chain,
        "vault_updated": str(VAULT_ENV),
    }
    OUT_JSON.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
