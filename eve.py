"""
eve.py
======
Eve – the eavesdropper performing an intercept-and-resend attack.

For every transmitted qubit Eve may:
  1. intercept the qubit,
  2. choose a random Z / X basis,
  3. measure the qubit (real projective measurement),
  4. re-prepare (resend) a fresh qubit in the state implied by her result.

Eve's measurement disturbs the qubit whenever her basis differs from
Alice's basis, which is exactly what allows Alice and Bob to detect her.

This module only decides *which* qubits Eve attacks and *which* basis she
uses.  The actual quantum measurement + resend is executed inside
``quantum_circuits.build_transmission_circuit``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Sequence

from utils import make_rng, coin_flips, random_bases
from config import BASIS_Z, BASIS_X


@dataclass
class Eve:
    """Configuration of Eve's attack."""

    num_qubits: int = 100
    interception_probability: float = 1.0
    seed: Optional[int] = None

    intercepted: List[int] = field(default_factory=list)     # indices attacked
    bases: List[Optional[str]] = field(default_factory=list)  # per-qubit basis

    # ------------------------------------------------------------------
    def plan_attack(self, n: Optional[int] = None) -> List[Optional[str]]:
        """Decide which qubits to intercept and in which basis.

        Returns a list of length ``num_qubits`` where each element is
        ``'Z'``, ``'X'`` (qubit intercepted) or ``None`` (untouched).
        """
        n = n if n is not None else self.num_qubits
        rng = make_rng(None if self.seed is None else self.seed + 2000)
        attack_flags = coin_flips(self.interception_probability, n, rng)

        eve_choices = random_bases(n, rng, labels=(BASIS_Z, BASIS_X))
        self.bases = [bs if flag else None for flag, bs in zip(attack_flags, eve_choices)]
        self.intercepted = [i for i, flag in enumerate(attack_flags) if flag]
        return self.bases

    # ------------------------------------------------------------------
    @property
    def interception_rate(self) -> float:
        """Fraction of qubits actually intercepted (empirical)."""
        if self.num_qubits == 0:
            return 0.0
        return len(self.intercepted) / self.num_qubits


# ---------------------------------------------------------------------------
# Functional helpers
# ---------------------------------------------------------------------------
def choose_interception_indices(n: int, probability: float, seed: Optional[int] = None) -> List[int]:
    """Return the indices of the qubits Eve decides to intercept."""
    rng = make_rng(seed)
    return [i for i, flag in enumerate(coin_flips(probability, n, rng)) if flag]


def generate_eve_bases(
    n: int, probability: float, seed: Optional[int] = None
) -> List[Optional[str]]:
    """Return a per-qubit Eve basis list (``None`` = no interception)."""
    eve = Eve(num_qubits=n, interception_probability=probability, seed=seed)
    return eve.plan_attack(n)
