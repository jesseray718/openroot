"""Seal / verify. id is never part of the hashed material."""
from __future__ import annotations
import json
from typing import Dict, Any
from .schema import Tidbit

def seal_record(tidbit: Tidbit) -> Dict[str, Any]:
    tidbit.seal()
    return tidbit.canonical_dict()

def verify_seal(record: Dict[str, Any], claimed_id: str) -> bool:
    """Recompute id from material that excludes id (and blake3_mode)."""
    import blake3
    material = dict(record)
    material.pop("id", None)
    material.pop("blake3_mode", None)
    # normalize any enum leftovers if present
    if isinstance(material.get("kind"), str) is False and hasattr(material.get("kind"), "value"):
        material["kind"] = material["kind"].value
    if "receipt" in material and isinstance(material["receipt"].get("basis"), str) is False:
        b = material["receipt"].get("basis")
        if hasattr(b, "value"):
            material["receipt"]["basis"] = b.value
    payload = json.dumps(material, sort_keys=True, separators=(",", ":")).encode()
    computed = "t:" + blake3.blake3(payload).hexdigest()
    return computed == claimed_id
