"""
bb84_protocol.py
================
A thin, readable façade that ties the individual BB84 building blocks
together.  ``BB84Protocol`` is the object the Streamlit app and the Jupyter
notebook use to run the protocol step by step.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence

from config import ExperimentConfig
from alice import Alice
from bob import Bob
from eve import Eve
from basis_sifting import sift_keys
from qber_analysis import public_sample_verification
from quantum_simulation import run_bb84_experiment, run_transmission, make_simulator
from quantum_circuits import build_transmission_circuit, draw_circuit
from utils import save_json


class BB84Protocol:
    """Object-oriented wrapper around the complete BB84 workflow."""

    def __init__(self, config: Optional[ExperimentConfig] = None):
        self.config = (config or ExperimentConfig()).validated()

    # ------------------------------------------------------------------
    def run(self) -> Dict[str, object]:
        """Execute the whole protocol and return the full result record."""
        return run_bb84_experiment(self.config)

    # ------------------------------------------------------------------
    def build_circuits(self) -> List:
        """Build the transmission circuits for the current configuration.

        Useful for showing real Qiskit circuit diagrams on the
        "Quantum Circuits" page.
        """
        cfg = self.config
        alice = Alice(num_qubits=cfg.num_qubits, seed=cfg.seed)
        alice.generate_all()
        bob = Bob(num_qubits=cfg.num_qubits, seed=cfg.seed)
        bob.generate_bases()

        eve_bases = None
        if cfg.eve_on and cfg.eve_probability > 0:
            eve = Eve(cfg.num_qubits, cfg.eve_probability, cfg.seed)
            eve_bases = eve.plan_attack()
        return alice.transmission_circuits(bob.bases, eve_bases)

    # ------------------------------------------------------------------
    def example_circuits(self) -> Dict[str, object]:
        """Return four illustrative single-qubit circuits for teaching."""
        return {
            "alice_z0": build_transmission_circuit(0, "Z", "Z"),
            "alice_z1": build_transmission_circuit(1, "Z", "Z"),
            "alice_x0": build_transmission_circuit(0, "X", "X"),
            "alice_x1": build_transmission_circuit(1, "X", "X"),
            "eve_attack": build_transmission_circuit(0, "Z", "Z", eve_basis="X"),
        }

    # ------------------------------------------------------------------
    def run_and_save(self, path: str = "results/simulation_results.json") -> Dict[str, object]:
        """Run the protocol and persist the record as JSON."""
        result = self.run()
        save_json(result, path)
        return result


# ---------------------------------------------------------------------------
# Convenience function used by main.py and the notebook
# ---------------------------------------------------------------------------
def run_bb84(
    num_qubits: int = 400,
    seed: int = 42,
    eve_on: bool = False,
    eve_probability: float = 1.0,
    noise_on: bool = False,
) -> Dict[str, object]:
    """One-liner to run a complete BB84 experiment."""
    cfg = ExperimentConfig(
        num_qubits=num_qubits,
        seed=seed,
        eve_on=eve_on,
        eve_probability=eve_probability,
        noise_on=noise_on,
    )
    return BB84Protocol(cfg).run()
