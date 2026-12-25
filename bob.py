"""
bob.py
======
Bob – the quantum receiver.

Bob is responsible for:
  * independently choosing random measurement bases,
  * measuring the received qubits in those bases,
  * comparing his bases with Alice's during the public discussion.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Sequence

import numpy as np

from utils import make_rng, random_bases
from quantum_circuits import build_measurement_circuit


@dataclass
class Bob:
    """Represents Bob's measurement bases and recorded outcomes."""

    num_qubits: int = 100
    seed: Optional[int] = None
    bases: List[str] = field(default_factory=list)
    results: List[int] = field(default_factory=list)

    # ------------------------------------------------------------------
    def generate_bases(self) -> List[str]:
        """Choose Bob's measurement bases independently of Alice.

        Bob uses a different seed offset so that his bases are independent
        from Alice's but still reproducible.
        """
        rng = make_rng(None if self.seed is None else self.seed + 1000)
        self.bases = random_bases(self.num_qubits, rng)
        return self.bases

    # ------------------------------------------------------------------
    def compare_bases(self, alice_bases: Sequence[str]) -> List[int]:
        """Return the positions where Bob's and Alice's bases agree."""
        if len(alice_bases) != len(self.bases):
            raise ValueError("basis arrays must have the same length")
        return [i for i, (a, b) in enumerate(zip(alice_bases, self.bases)) if a == b]

    def measurement_circuits(self, measurement_bases: Sequence[str]) -> list:
        """Build single-qubit measurement circuits for demonstration.

        These are used on the fundamentals page (histograms) and are not
        used for the end-to-end protocol, where the measurement is embedded
        inside the transmission circuit.
        """
        return [build_measurement_circuit(1, bs, bs) for bs in measurement_bases]


# ---------------------------------------------------------------------------
# Functional helpers
# ---------------------------------------------------------------------------
def generate_measurement_bases(n: int, seed: Optional[int] = None) -> List[str]:
    """Standalone helper: ``n`` random measurement bases."""
    return random_bases(n, make_rng(seed))


def extract_measured_bits(counts_list: list) -> List[int]:
    """Convert a list of Aer ``counts`` dicts into a list of measured bits."""
    bits: List[int] = []
    for counts in counts_list:
        if not counts:
            bits.append(0)
            continue
        # A single-shot result is like {'0': 1} or {'1': 1}; take the
        # most frequent outcome defensively.
        outcome = max(counts, key=counts.get)
        bits.append(int(outcome[-1]))
    return bits
