"""
utils.py
========
Small, dependency-light helper functions shared by the whole BB84 project:
random-number helpers, bit-list conversions, and safe CSV / JSON I/O.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, Iterable, List, Sequence

import numpy as np

from config import RESULTS_DIR


# ---------------------------------------------------------------------------
# Random helpers (reproducible)
# ---------------------------------------------------------------------------
def make_rng(seed: int | None = None) -> np.random.Generator:
    """Create a NumPy random generator.

    Using an explicit generator (instead of the global numpy random state)
    makes every experiment reproducible and independent.
    """
    return np.random.default_rng(seed)


def random_bits(n: int, rng: np.random.Generator) -> List[int]:
    """Return a list of ``n`` random classical bits (0/1)."""
    if n < 0:
        raise ValueError("n must be non-negative")
    return rng.integers(0, 2, size=n).astype(int).tolist()


def random_bases(n: int, rng: np.random.Generator, labels: Sequence[str] = ("Z", "X")) -> List[str]:
    """Return a list of ``n`` random basis labels chosen uniformly."""
    if n < 0:
        raise ValueError("n must be non-negative")
    idx = rng.integers(0, len(labels), size=n)
    return [labels[i] for i in idx]


def coin_flips(probability: float, n: int, rng: np.random.Generator) -> List[bool]:
    """Return ``n`` booleans, True with the given probability."""
    if not 0.0 <= probability <= 1.0:
        raise ValueError("probability must be in [0, 1]")
    return (rng.random(n) < probability).tolist()


# ---------------------------------------------------------------------------
# Bit-list helpers
# ---------------------------------------------------------------------------
def bits_to_string(bits: Iterable[int]) -> str:
    """Convert an iterable of bits into a compact string like ``0101101``."""
    return "".join(str(int(b)) for b in bits)


def string_to_bits(text: str) -> List[int]:
    """Convert a string of '0'/'1' characters into a list of ints."""
    cleaned = [c for c in text if c in "01"]
    return [int(c) for c in cleaned]


def mismatch_count(a: Sequence[int], b: Sequence[int]) -> int:
    """Number of positions where two equal-length bit sequences differ."""
    if len(a) != len(b):
        raise ValueError("sequences must have the same length")
    return int(sum(1 for x, y in zip(a, b) if int(x) != int(y)))


def count_mismatches_by_index(a: Sequence[int], b: Sequence[int], indices: Sequence[int]) -> int:
    """Number of mismatches restricted to the given index positions."""
    return int(sum(1 for i in indices if int(a[i]) != int(b[i])))


# ---------------------------------------------------------------------------
# Persistence helpers
# ---------------------------------------------------------------------------
def _to_jsonable(obj: Any) -> Any:
    """Recursively convert numpy types into JSON-serialisable Python types."""
    if isinstance(obj, dict):
        return {str(k): _to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_to_jsonable(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    return obj


def save_json(data: Dict[str, Any], path: str) -> str:
    """Write ``data`` to ``path`` as pretty JSON; create folders if needed."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(_to_jsonable(data), fh, indent=2)
    return path


def load_json(path: str) -> Dict[str, Any]:
    """Read a JSON file produced by :func:`save_json`."""
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def default_results_path(filename: str) -> str:
    """Return an absolute path inside the project ``results/`` folder."""
    return os.path.join(RESULTS_DIR, filename)


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Division that returns ``default`` instead of raising on zero."""
    return float(numerator) / float(denominator) if denominator else default


def human_bytes(num_bytes: float) -> str:
    """Format a byte count in a human readable way."""
    for unit in ("B", "KB", "MB", "GB"):
        if num_bytes < 1024.0:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024.0
    return f"{num_bytes:.1f} TB"
