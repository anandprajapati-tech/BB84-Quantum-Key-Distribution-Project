"""
alice.py
========
Alice – the quantum sender.

Alice is responsible for:
  * generating random classical bits,
  * choosing random encodings bases (Z / X),
  * encoding each bit into a quantum state (real Qiskit circuits).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

import numpy as np

from config import BASIS_Z, BASIS_X
from quantum_circuits import build_state_preparation_circuit, build_transmission_circuit
from utils import make_rng, random_bits, random_bases
from qiskit import QuantumCircuit


@dataclass
class Alice:
    """Represents Alice's local (classical + quantum) resources."""

    num_qubits: int = 100
    seed: Optional[int] = None
    bits: List[int] = field(default_factory=list)
    bases: List[str] = field(default_factory=list)

    # ------------------------------------------------------------------
    def generate_bits(self) -> List[int]:
        """Generate ``num_qubits`` random classical bits."""
        rng = make_rng(self.seed)
        self.bits = random_bits(self.num_qubits, rng)
        return self.bits

    def generate_bases(self) -> List[str]:
        """Generate ``num_qubits`` random basis choices (Z / X)."""
        # A different stream offset keeps bits and bases independent but
        # still fully reproducible from the single seed.
        rng = make_rng(None if self.seed is None else self.seed + 1)
        self.bases = random_bases(self.num_qubits, rng)
        return self.bases

    def generate_all(self) -> None:
        """Generate bits and bases in one call."""
        self.generate_bits()
        self.generate_bases()

    # ------------------------------------------------------------------
    def prepare_states(self) -> List[QuantumCircuit]:
        """Return Alice's state-preparation circuits (without measurement)."""
        if not self.bits or not self.bases:
            raise ValueError("Call generate_all() before prepare_states()")
        return [build_state_preparation_circuit(b, bs) for b, bs in zip(self.bits, self.bases)]

    def transmission_circuits(self, bob_bases: List[str], eve_bases: List[Optional[str]] | None = None):
        """Build the full transmission circuits for all qubits.

        ``eve_bases[i]`` is either ``'Z'``, ``'X'`` (Eve intercepts qubit i)
        or ``None`` (Eve does not touch qubit i).
        """
        if not self.bits or not self.bases:
            raise ValueError("Call generate_all() before transmission_circuits()")
        if len(bob_bases) != len(self.bits):
            raise ValueError("bob_bases length must match number of qubits")
        if eve_bases is not None and len(eve_bases) != len(self.bits):
            raise ValueError("eve_bases length must match number of qubits")

        circuits = []
        for i, (bit, ab) in enumerate(zip(self.bits, self.bases)):
            eve_basis = eve_bases[i] if eve_bases is not None else None
            circuits.append(build_transmission_circuit(bit, ab, bob_bases[i], eve_basis))
        return circuits


# ---------------------------------------------------------------------------
# Functional helpers (kept separate from the class for easy testing)
# ---------------------------------------------------------------------------
def generate_random_bits(n: int, seed: Optional[int] = None) -> List[int]:
    """Standalone helper: ``n`` random bits."""
    return random_bits(n, make_rng(seed))


def generate_random_bases(n: int, seed: Optional[int] = None) -> List[str]:
    """Standalone helper: ``n`` random bases."""
    return random_bases(n, make_rng(seed))


def alice_encode(bit: int, basis: str) -> QuantumCircuit:
    """Encode a single bit in a basis and return the preparation circuit."""
    return build_state_preparation_circuit(bit, basis)
