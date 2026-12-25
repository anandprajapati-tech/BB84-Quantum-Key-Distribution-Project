"""
basis_sifting.py
================
Public basis reconciliation ("sifting").

Alice and Bob publicly announce which basis they used for each qubit.
Only the positions where the two bases agree are kept; all other positions
are discarded.  In an ideal, noiseless channel without an eavesdropper the
surviving bits always agree.

Sifting leaks **no** information about the bit values because only the
bases are revealed, never the measured bits.
"""

from __future__ import annotations

from typing import Dict, List, Sequence

from utils import safe_divide


def matching_indices(alice_bases: Sequence[str], bob_bases: Sequence[str]) -> List[int]:
    """Return the indices where Alice's and Bob's bases agree."""
    if len(alice_bases) != len(bob_bases):
        raise ValueError("basis arrays must have the same length")
    return [i for i, (a, b) in enumerate(zip(alice_bases, bob_bases)) if a == b]


def discarded_indices(alice_bases: Sequence[str], bob_bases: Sequence[str]) -> List[int]:
    """Return the indices where the bases disagree (discarded positions)."""
    if len(alice_bases) != len(bob_bases):
        raise ValueError("basis arrays must have the same length")
    return [i for i, (a, b) in enumerate(zip(alice_bases, bob_bases)) if a != b]


def sift_keys(
    alice_bases: Sequence[str],
    bob_bases: Sequence[str],
    alice_bits: Sequence[int],
    bob_results: Sequence[int],
) -> Dict[str, object]:
    """Perform basis sifting and return a rich, self-describing result.

    Keys of the returned dictionary
    -------------------------------
    matching_indices   : positions kept
    discarded_indices  : positions thrown away
    alice_sifted_key   : Alice's surviving bits
    bob_sifted_key     : Bob's surviving bits
    sifted_length      : number of surviving bits
    sifting_ratio      : sifted_length / total qubits
    errors_in_sifted   : mismatches inside the sifted key (should be 0 and
                         small respectively for ideal / eavesdropped runs)
    """
    keep = matching_indices(alice_bases, bob_bases)
    drop = discarded_indices(alice_bases, bob_bases)

    alice_key = [int(alice_bits[i]) for i in keep]
    bob_key = [int(bob_results[i]) for i in keep]

    errors = int(sum(1 for a, b in zip(alice_key, bob_key) if a != b))

    return {
        "matching_indices": keep,
        "discarded_indices": drop,
        "alice_sifted_key": alice_key,
        "bob_sifted_key": bob_key,
        "sifted_length": len(keep),
        "sifting_ratio": safe_divide(len(keep), len(alice_bases)),
        "errors_in_sifted": errors,
        "error_rate_in_sifted": safe_divide(errors, len(keep)),
    }
