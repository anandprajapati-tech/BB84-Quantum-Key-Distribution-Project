"""
config.py
=========
Central configuration for the BB84 Quantum Key Distribution and
Eavesdropper Detection Simulator.

All tunable parameters live here so that every other module (protocol,
simulation, Streamlit app, notebook, tests) stays consistent.

The values are chosen for an educational, beginner-level simulation and
do NOT represent real-world quantum hardware parameters.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field, asdict
from typing import List

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(PROJECT_ROOT, "results")
FIGURES_DIR = os.path.join(RESULTS_DIR, "figures")
SCREENSHOTS_DIR = os.path.join(PROJECT_ROOT, "screenshots")
ASSETS_DIR = os.path.join(PROJECT_ROOT, "assets")

for _d in (RESULTS_DIR, FIGURES_DIR, SCREENSHOTS_DIR, ASSETS_DIR):
    os.makedirs(_d, exist_ok=True)

# ---------------------------------------------------------------------------
# Labels used across the project
# ---------------------------------------------------------------------------
BASIS_Z = "Z"          # rectilinear basis {|0>, |1>}
BASIS_X = "X"          # diagonal basis    {|+>, |->}
BASES: List[str] = [BASIS_Z, BASIS_X]

# ---------------------------------------------------------------------------
# Default experiment parameters (Beginner Project 8 friendly)
# ---------------------------------------------------------------------------
DEFAULT_NUM_QUBITS: int = 400     # number of transmitted qubits per run
DEFAULT_SEED: int = 42            # reproducible random seed
DEFAULT_EVE_PROBABILITY: float = 0.0    # 0.0 .. 1.0
DEFAULT_SAMPLE_FRACTION: float = 0.25   # 25% of sifted key used for checking
QBER_THRESHOLD: float = 0.11      # educational security threshold (11%)

# Interception probabilities explored by the experiments
EVE_PROBABILITY_LEVELS: List[float] = [0.0, 0.25, 0.50, 0.75, 1.00]

# Monte Carlo configuration (optional extension)
DEFAULT_MONTE_CARLO_TRIALS: int = 20
DEFAULT_MONTE_CARLO_QUBITS: int = 200

# ---------------------------------------------------------------------------
# Optional noise configuration (educational extension)
# ---------------------------------------------------------------------------
DEFAULT_DEPOLARIZING_P: float = 0.02     # depolarizing probability per gate
DEFAULT_READOUT_ERROR_P: float = 0.02    # per-qubit measurement bit-flip error

# ---------------------------------------------------------------------------
# One-Time Pad demonstration
# ---------------------------------------------------------------------------
DEFAULT_OTP_MESSAGE: str = "QUANTUM"


@dataclass
class ExperimentConfig:
    """Container describing a single BB84 experiment run."""

    num_qubits: int = DEFAULT_NUM_QUBITS
    seed: int = DEFAULT_SEED
    eve_on: bool = False
    eve_probability: float = DEFAULT_EVE_PROBABILITY
    noise_on: bool = False
    depolarizing_p: float = DEFAULT_DEPOLARIZING_P
    readout_error_p: float = DEFAULT_READOUT_ERROR_P
    sample_fraction: float = DEFAULT_SAMPLE_FRACTION
    qber_threshold: float = QBER_THRESHOLD

    def to_dict(self) -> dict:
        """Return a plain dictionary (useful for JSON export)."""
        return asdict(self)

    def validated(self) -> "ExperimentConfig":
        """Clamp / validate fields and return a safe copy."""
        n = int(max(1, self.num_qubits))
        p = float(min(1.0, max(0.0, self.eve_probability)))
        s = float(min(0.9, max(0.0, self.sample_fraction)))
        return ExperimentConfig(
            num_qubits=n,
            seed=int(self.seed),
            eve_on=bool(self.eve_on),
            eve_probability=p,
            noise_on=bool(self.noise_on),
            depolarizing_p=float(min(1.0, max(0.0, self.depolarizing_p))),
            readout_error_p=float(min(1.0, max(0.0, self.readout_error_p))),
            sample_fraction=s,
            qber_threshold=float(self.qber_threshold),
        )
