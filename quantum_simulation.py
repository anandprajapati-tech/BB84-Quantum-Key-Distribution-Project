"""
quantum_simulation.py
=====================
Execution layer: runs the BB84 protocol on the Qiskit **Aer** simulator.

Key design choices
------------------
* Each qubit is transmitted with exactly **one shot** – a single physical
  transmission.  We never measure several copies of an unknown qubit.
* Eve's intercept-and-resend is part of the quantum circuit itself
  (mid-circuit measurement + classically-conditioned re-preparation).
* Optional noise (depolarizing + readout error) can be enabled to model an
  imperfect channel – this is an *educational extension* to Beginner
  Project 8.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence

import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, depolarizing_error, ReadoutError

from alice import Alice
from bob import Bob, extract_measured_bits
from eve import Eve
from basis_sifting import sift_keys
from qber_analysis import public_sample_verification, compute_qber
from config import ExperimentConfig, QBER_THRESHOLD
from quantum_circuits import build_measurement_circuit
from utils import make_rng


# ---------------------------------------------------------------------------
# Simulator / noise model
# ---------------------------------------------------------------------------
def build_noise_model(
    depolarizing_p: float = 0.02, readout_error_p: float = 0.02
) -> NoiseModel:
    """Create a simple educational noise model.

    * depolarizing error after every single-qubit gate (x, h)
    * symmetric readout (measurement) error on every qubit
    """
    nm = NoiseModel()
    if depolarizing_p > 0:
        nm.add_all_qubit_quantum_error(depolarizing_error(depolarizing_p, 1), ["x", "h"])
    if readout_error_p > 0:
        p = float(readout_error_p)
        nm.add_all_qubit_readout_error(ReadoutError([[1 - p, p], [p, 1 - p]]))
    return nm


def make_simulator(cfg: ExperimentConfig) -> AerSimulator:
    """Return an Aer simulator, optionally configured with a noise model."""
    if cfg.noise_on:
        nm = build_noise_model(cfg.depolarizing_p, cfg.readout_error_p)
        return AerSimulator(noise_model=nm)
    return AerSimulator()


# ---------------------------------------------------------------------------
# Core experiment
# ---------------------------------------------------------------------------
def run_transmission(
    simulator: AerSimulator,
    circuits: Sequence[QuantumCircuit],
    seed: Optional[int] = None,
) -> List[int]:
    """Run every transmission circuit once and return Bob's measured bits.

    ``seed`` is forwarded to Aer's ``seed_simulator`` so that a given
    experiment is bit-for-bit reproducible.  The measurement outcomes are
    still genuine quantum-random values produced by the simulator - the seed
    only makes that randomness repeatable, it does not make it deterministic.
    """
    # Aer can execute a whole list of circuits in a single job; this is much
    # faster than launching one job per qubit.
    run_kwargs: Dict[str, object] = {"shots": 1, "memory": False}
    if seed is not None:
        run_kwargs["seed_simulator"] = int(seed)
    result = simulator.run(list(circuits), **run_kwargs).result()
    counts_list = [result.get_counts(i) for i in range(len(circuits))]
    return extract_measured_bits(counts_list)


def run_bb84_experiment(cfg: ExperimentConfig) -> Dict[str, object]:
    """Run the complete BB84 protocol once and return a detailed record.

    The returned dictionary contains every intermediate value (bits, bases,
    keys, QBER, verdict, …) so that the Streamlit app, notebook and reports
    can display real experimental data.
    """
    cfg = cfg.validated()

    # --- 1. Alice ------------------------------------------------------
    alice = Alice(num_qubits=cfg.num_qubits, seed=cfg.seed)
    alice.generate_all()

    # --- 2. Bob --------------------------------------------------------
    bob = Bob(num_qubits=cfg.num_qubits, seed=cfg.seed)
    bob.generate_bases()

    # --- 3. Eve (optional) --------------------------------------------
    eve_bases: Optional[List[Optional[str]]] = None
    intercepted: List[int] = []
    if cfg.eve_on and cfg.eve_probability > 0:
        eve = Eve(
            num_qubits=cfg.num_qubits,
            interception_probability=cfg.eve_probability,
            seed=cfg.seed,
        )
        eve_bases = eve.plan_attack()
        intercepted = list(eve.intercepted)

    # --- 4. Build & execute the quantum circuits ----------------------
    circuits = alice.transmission_circuits(bob.bases, eve_bases)
    simulator = make_simulator(cfg)
    bob.results = run_transmission(simulator, circuits, seed=cfg.seed)

    # --- 5. Basis sifting ---------------------------------------------
    sifting = sift_keys(alice.bases, bob.bases, alice.bits, bob.results)

    # --- 6. QBER / sample verification ---------------------------------
    qber = public_sample_verification(
        sifting["alice_sifted_key"],
        sifting["bob_sifted_key"],
        sample_fraction=cfg.sample_fraction,
        threshold=cfg.qber_threshold,
        seed=cfg.seed,
    )
    full_errors, full_qber = compute_qber(
        sifting["alice_sifted_key"], sifting["bob_sifted_key"]
    )

    return {
        # configuration
        "config": cfg.to_dict(),
        # Alice
        "alice_bits": alice.bits,
        "alice_bases": alice.bases,
        # Bob
        "bob_bases": bob.bases,
        "bob_results": bob.results,
        # Eve
        "eve_on": bool(cfg.eve_on and cfg.eve_probability > 0),
        "eve_probability": cfg.eve_probability,
        "eve_bases": eve_bases,
        "eve_intercepted_indices": intercepted,
        "eve_intercepted_count": len(intercepted),
        "eve_actual_rate": (len(intercepted) / cfg.num_qubits) if cfg.num_qubits else 0.0,
        # sifting
        "matching_indices": sifting["matching_indices"],
        "discarded_indices": sifting["discarded_indices"],
        "alice_sifted_key": sifting["alice_sifted_key"],
        "bob_sifted_key": sifting["bob_sifted_key"],
        "sifted_length": sifting["sifted_length"],
        "sifting_ratio": sifting["sifting_ratio"],
        "errors_in_sifted": sifting["errors_in_sifted"],
        "error_rate_in_sifted": sifting["error_rate_in_sifted"],
        # QBER
        "sample_indices": qber["sample_indices"],
        "checked_bits": qber["checked_bits"],
        "matching_bits": qber["matching_bits"],
        "mismatching_bits": qber["mismatching_bits"],
        "qber": qber["qber"],
        "qber_percent": qber["qber_percent"],
        "threshold": qber["threshold"],
        "threshold_percent": qber["threshold_percent"],
        "secure": qber["secure"],
        "verdict": qber["verdict"],
        "final_alice_key": qber["remaining_alice_key"],
        "final_bob_key": qber["remaining_bob_key"],
        "final_key_length": qber["remaining_length"],
        "full_key_errors": full_errors,
        "full_key_qber": full_qber,
    }


# ---------------------------------------------------------------------------
# Histogram helper (used on the Quantum Fundamentals page)
# ---------------------------------------------------------------------------
def run_measurement_histogram(
    bit: int,
    prepare_basis: str,
    measure_basis: str,
    shots: int = 1024,
    noise_on: bool = False,
    seed: Optional[int] = None,
) -> Dict[str, int]:
    """Return measurement-count statistics for a prepared state.

    A Z-state measured in the X basis (or vice versa) yields an
    approximately 50/50 histogram – the visible signature of quantum
    measurement disturbance.
    """
    circuit = build_measurement_circuit(bit, prepare_basis, measure_basis)
    simulator = AerSimulator(noise_model=build_noise_model() if noise_on else None)
    run_kwargs: Dict[str, object] = {"shots": shots}
    if seed is not None:
        run_kwargs["seed_simulator"] = int(seed)
    counts = simulator.run(circuit, **run_kwargs).result().get_counts()
    # normalise keys to '0'/'1'
    return {str(k)[-1]: int(v) for k, v in counts.items()}


def statevector_of(bit: int, basis: str) -> np.ndarray:
    """Return the statevector of an encoded single qubit (for teaching)."""
    from quantum_circuits import build_state_preparation_circuit

    sv = Statevector(build_state_preparation_circuit(bit, basis))
    return np.asarray(sv.data)


# ---------------------------------------------------------------------------
# Monte-Carlo experiments (optional extension)
# ---------------------------------------------------------------------------
def run_monte_carlo(
    eve_probabilities: Sequence[float],
    trials: int,
    num_qubits: int,
    base_seed: int = 42,
    noise_on: bool = False,
    depolarizing_p: float = 0.02,
    readout_error_p: float = 0.02,
) -> List[Dict[str, object]]:
    """Repeat the protocol many times for several interception rates.

    Returns one record per (probability, trial) with the observed QBER,
    sifted length, error count and detection flag.
    """
    records: List[Dict[str, object]] = []
    for p in eve_probabilities:
        for t in range(trials):
            cfg = ExperimentConfig(
                num_qubits=num_qubits,
                seed=base_seed + t,
                eve_on=p > 0,
                eve_probability=p,
                noise_on=noise_on,
                depolarizing_p=depolarizing_p,
                readout_error_p=readout_error_p,
            )
            res = run_bb84_experiment(cfg)
            records.append(
                {
                    "eve_probability": float(p),
                    "trial": int(t),
                    "seed": int(base_seed + t),
                    "sifted_length": int(res["sifted_length"]),
                    "errors_in_sifted": int(res["errors_in_sifted"]),
                    "error_rate_in_sifted": float(res["error_rate_in_sifted"]),
                    "qber_percent": float(res["qber_percent"]),
                    "checked_bits": int(res["checked_bits"]),
                    "mismatching_bits": int(res["mismatching_bits"]),
                    "detected": bool(not res["secure"]),
                    "secure": bool(res["secure"]),
                }
            )
    return records
