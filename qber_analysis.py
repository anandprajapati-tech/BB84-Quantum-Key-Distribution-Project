"""
qber_analysis.py
================
Quantum Bit Error Rate (QBER) estimation and public sample verification.

After sifting, Alice and Bob compare a *random sample* of their bits over a
public (authenticated) classical channel to estimate the error rate:

    QBER = (mismatched check bits / total check bits) * 100 %

If the observed QBER is above an agreed threshold (11 % by default), the
key is rejected and the protocol is aborted.  The disclosed check bits are
**always removed** from the final key – they are never used as secret
material.
"""

from __future__ import annotations

from typing import Dict, List, Sequence, Tuple

from config import QBER_THRESHOLD
from utils import make_rng, safe_divide


def select_sample_indices(
    key_length: int, sample_fraction: float, seed: int | None = None
) -> List[int]:
    """Randomly choose the positions used for the public check.

    The returned list is sorted for readability. At least one bit is chosen
    when the sifted key is non-empty.
    """
    if key_length <= 0:
        return []
    fraction = float(min(0.9, max(0.0, sample_fraction)))
    k = max(1, int(round(key_length * fraction)))
    k = min(k, key_length - 0 if key_length > 1 else 1)
    rng = make_rng(None if seed is None else seed + 3000)
    idx = rng.choice(key_length, size=k, replace=False)
    return sorted(int(i) for i in idx)


def public_sample_verification(
    alice_key: Sequence[int],
    bob_key: Sequence[int],
    sample_fraction: float = 0.25,
    threshold: float = QBER_THRESHOLD,
    seed: int | None = None,
) -> Dict[str, object]:
    """Run the public sample test and return a self-describing result.

    Returns
    -------
    dict with keys:
        sample_indices       : disclosed positions
        checked_bits         : number of compared bits
        matching_bits        : number of equal bits
        mismatching_bits     : number of different bits
        qber                 : observed QBER as a fraction (0.0 .. 1.0)
        qber_percent         : observed QBER expressed in percent
        threshold            : security threshold (fraction)
        threshold_percent    : security threshold in percent
        secure               : True if qber <= threshold
        verdict              : human-readable verdict string
        remaining_alice_key  : candidate key with disclosed bits removed
        remaining_bob_key    : candidate key with disclosed bits removed
        remaining_length     : length of the remaining candidate key
    """
    if len(alice_key) != len(bob_key):
        raise ValueError("the two keys must have the same length")

    idx = select_sample_indices(len(alice_key), sample_fraction, seed)
    checked = len(idx)
    mismatches = int(sum(1 for i in idx if int(alice_key[i]) != int(bob_key[i])))
    matches = checked - mismatches
    qber = safe_divide(mismatches, checked)
    secure = qber <= threshold

    disclosed = set(idx)
    remaining_alice = [int(b) for i, b in enumerate(alice_key) if i not in disclosed]
    remaining_bob = [int(b) for i, b in enumerate(bob_key) if i not in disclosed]

    if secure:
        verdict = "ACCEPTED – no eavesdropper detected by the sample test"
    else:
        verdict = "REJECTED – QBER above threshold, key discarded"

    return {
        "sample_indices": idx,
        "checked_bits": checked,
        "matching_bits": matches,
        "mismatching_bits": mismatches,
        "qber": qber,
        "qber_percent": qber * 100.0,
        "threshold": float(threshold),
        "threshold_percent": float(threshold) * 100.0,
        "secure": bool(secure),
        "verdict": verdict,
        "remaining_alice_key": remaining_alice,
        "remaining_bob_key": remaining_bob,
        "remaining_length": len(remaining_alice),
    }


def compute_qber(alice_key: Sequence[int], bob_key: Sequence[int]) -> Tuple[int, float]:
    """Return ``(errors, qber_fraction)`` over the *entire* key."""
    if len(alice_key) != len(bob_key):
        raise ValueError("the two keys must have the same length")
    errors = int(sum(1 for a, b in zip(alice_key, bob_key) if int(a) != int(b)))
    return errors, safe_divide(errors, len(alice_key))
