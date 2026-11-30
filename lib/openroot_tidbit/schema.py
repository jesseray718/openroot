"""TIDBIT_SPEC v2 target schema (logical grain).
id = t:<blake3_hex of canonical JSON record excluding the id field itself>.
blake3_mode is non-hashed and never enters the digest material.
"""
from __future__ import annotations
import json
from dataclasses import dataclass, field, asdict
from typing import List, Optional, Dict, Any
from enum import Enum

TIDBIT_SCHEMA_VERSION = "openroot.tidbit.v1"

class Kind(str, Enum):
    text = "text"
    code = "code"
    config = "config"
    note = "note"
    script = "script"
    data = "data"
    model = "model"
    receipt = "receipt"

class Basis(str, Enum):
    measured = "measured"
    estimate_manual = "estimate_manual"
    estimate_derived = "estimate_derived"
    landauer_lower_bound = "landauer_lower_bound"
    derived = "derived"
    hypothesis_pending_bench = "hypothesis_pending_bench"

@dataclass
class Content:
    path: str
    sha256: str
    blake3: str
    size: int
    mtime: float

@dataclass
class Provenance:
    repo: str
    commit: str
    snapshot_root: str
    file_blake3: str

@dataclass
class Semantics:
    source: str = ""
    action: str = ""
    destination: str = ""
    tags: List[str] = field(default_factory=list)

@dataclass
class Dependencies:
    required: List[str] = field(default_factory=list)
    optional: List[str] = field(default_factory=list)

@dataclass
class Energy:
    rapl_joules: Optional[float] = None
    landauer_bits: Optional[float] = None
    landauer_J: Optional[float] = None
    temperature_K: float = 298.15

@dataclass
class Receipt:
    claims_merkle_root: str = ""
    basis: Basis = Basis.hypothesis_pending_bench

@dataclass
class Tidbit:
    id: str
    version: int
    kind: Kind
    content: Content
    provenance: Provenance
    semantics: Semantics
    dependencies: Dependencies
    energy: Energy
    receipt: Receipt
    blake3_mode: str = "native"   # NON-HASHED; never inside digest material

    def material_for_digest(self) -> Dict[str, Any]:
        """Everything that is hashed. id and blake3_mode deliberately excluded."""
        d = asdict(self)
        d.pop("id", None)
        d.pop("blake3_mode", None)
        # normalize enums
        if isinstance(d.get("kind"), Enum):
            d["kind"] = d["kind"].value
        if isinstance(d.get("receipt", {}).get("basis"), Enum):
            d["receipt"]["basis"] = d["receipt"]["basis"].value
        return {
            "version": d["version"],
            "kind": d["kind"],
            "content": d["content"],
            "provenance": d["provenance"],
            "semantics": d["semantics"],
            "dependencies": d["dependencies"],
            "energy": d["energy"],
            "receipt": d["receipt"],
        }

    def compute_id(self) -> str:
        import blake3
        payload = json.dumps(self.material_for_digest(), sort_keys=True, separators=(",", ":")).encode()
        return "t:" + blake3.blake3(payload).hexdigest()

    def seal(self) -> "Tidbit":
        self.id = self.compute_id()
        return self

    def canonical_dict(self) -> Dict[str, Any]:
        """Full record including id (for storage/export). Not the digest material."""
        d = asdict(self)
        if isinstance(d.get("kind"), Enum):
            d["kind"] = d["kind"].value
        if isinstance(d.get("receipt", {}).get("basis"), Enum):
            d["receipt"]["basis"] = d["receipt"]["basis"].value
        return d
