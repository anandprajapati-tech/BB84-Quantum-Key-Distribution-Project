"""
Integration tests for the complete BB84 protocol on Qiskit Aer.

These tests verify the *physics* of the simulation (not just that code
runs): no eavesdropper -> zero errors; full intercept-and-resend -> QBER
approaching 25 %; partial interception -> intermediate QBER.
"""

import os
import tempfile

import pandas as pd
import pytest

from config import ExperimentConfig
from quantum_simulation import run_bb84_experiment, run_measurement_histogram
import data_analysis as da


# ---------------------------------------------------------------------------
# Ideal channel
# ---------------------------------------------------------------------------
def test_ideal_channel_has_no_errors():
    res = run_bb84_experiment(ExperimentConfig(num_qubits=800, seed=1, eve_on=False))
    assert res["errors_in_sifted"] == 0
    assert res["qber_percent"] == 0.0
    assert res["secure"] is True


def test_sifting_ratio_about_half():
    res = run_bb84_experiment(ExperimentConfig(num_qubits=1500, seed=2, eve_on=False))
    assert 0.45 < res["sifting_ratio"] < 0.55


def test_alice_and_bob_keys_agree_without_eve():
    res = run_bb84_experiment(ExperimentConfig(num_qubits=600, seed=3, eve_on=False))
    assert res["alice_sifted_key"] == res["bob_sifted_key"]


# ---------------------------------------------------------------------------
# Full intercept-and-resend attack
# ---------------------------------------------------------------------------
def test_full_attack_qber_approaches_25_percent():
    res = run_bb84_experiment(
        ExperimentConfig(num_qubits=2000, seed=4, eve_on=True, eve_probability=1.0)
    )
    # Theoretical value is 25 %; allow a statistical band.
    assert 0.20 <= res["full_key_qber"] <= 0.30
    assert res["secure"] is False


def test_partial_interception_trend_is_monotonic():
    qbers = []
    for p in (0.0, 0.5, 1.0):
        res = run_bb84_experiment(
            ExperimentConfig(num_qubits=1500, seed=5, eve_on=p > 0, eve_probability=p)
        )
        qbers.append(res["full_key_qber"])
    assert qbers[0] < qbers[1] < qbers[2]


# ---------------------------------------------------------------------------
# Measurement disturbance (the physical basis of detection)
# ---------------------------------------------------------------------------
def test_matching_basis_is_deterministic():
    counts = run_measurement_histogram(1, "Z", "Z", shots=500)
    assert counts.get("1", 0) == 500 and counts.get("0", 0) == 0


def test_mismatched_basis_is_random():
    counts = run_measurement_histogram(1, "Z", "X", shots=2000)
    ratio = counts.get("1", 0) / 2000
    assert 0.45 < ratio < 0.55


# ---------------------------------------------------------------------------
# Optional noise extension
# ---------------------------------------------------------------------------
def test_noise_introduces_errors():
    res = run_bb84_experiment(ExperimentConfig(num_qubits=1500, seed=6, noise_on=True))
    assert res["errors_in_sifted"] > 0
    assert res["sifted_length"] > 0


# ---------------------------------------------------------------------------
# Data export
# ---------------------------------------------------------------------------
def test_data_export_roundtrip():
    res = run_bb84_experiment(ExperimentConfig(num_qubits=200, seed=7, eve_on=False))
    df = da.scenario_dataframe([res])

    with tempfile.TemporaryDirectory() as tmp:
        csv_path = os.path.join(tmp, "sim.csv")
        df.to_csv(csv_path, index=False)
        loaded = pd.read_csv(csv_path)
        assert "qber_percent" in loaded.columns
        assert len(loaded) == 1
        assert loaded.iloc[0]["sifted_length"] == res["sifted_length"]


def test_application_modules_import():
    # The Streamlit app must import cleanly (guards against syntax errors).
    import importlib

    for module in ("app", "config", "alice", "bob", "eve", "quantum_circuits",
                   "bb84_protocol", "basis_sifting", "qber_analysis",
                   "quantum_simulation", "data_analysis", "visualization",
                   "otp_encryption", "utils"):
        importlib.import_module(module)
