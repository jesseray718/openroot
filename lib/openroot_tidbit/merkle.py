"""Merkle helpers. Convention pending confirmation against live pod (Block 1)."""
from __future__ import annotations
import hashlib
from typing import List, Tuple, Optional
try:
    import blake3
except ImportError:
    blake3 = None

class DigestFlowError(ValueError):
    pass

def _h(algo: str, data: bytes) -> bytes:
    if algo == "blake3":
        if blake3 is None: raise RuntimeError("pip install blake3")
        return blake3.blake3(data).digest()
    if algo == "blake2b256": return hashlib.blake2b(data, digest_size=32).digest()
    if algo == "sha256": return hashlib.sha256(data).digest()
    raise DigestFlowError(f"unsupported algo {algo}")

def merkle_root(leaves: List[bytes], algo: str = "sha256") -> bytes:
    if not leaves: raise ValueError("empty leaf set")
    level = list(leaves)
    while len(level) > 1:
        if len(level) % 2 == 1: level.append(level[-1])
        level = [_h(algo, level[i] + level[i+1]) for i in range(0, len(level), 2)]
    return level[0]

def inclusion_proof(leaves: List[bytes], index: int, algo: str = "sha256") -> List[Tuple[bytes, str]]:
    if not 0 <= index < len(leaves): raise IndexError("leaf index out of range")
    level, proof, idx = list(leaves), [], index
    while len(level) > 1:
        if len(level) % 2 == 1: level.append(level[-1])
        s = idx ^ 1
        proof.append((level[s], "L" if s < idx else "R"))
        level = [_h(algo, level[i] + level[i+1]) for i in range(0, len(level), 2)]
        idx //= 2
    return proof
