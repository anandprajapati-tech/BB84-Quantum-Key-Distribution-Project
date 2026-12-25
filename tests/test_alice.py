"""Tests for Alice's random generation and state preparation."""

import numpy as np
import pytest

from alice import Alice, generate_random_bits, generate_random_bases
from quantum_circuits import build_state_preparation_circuit


def test_random_bits_length_and_values():
    bits = generate_random_bits(100, seed=1)
    assert len(bits) == 100
    assert set(bits).issubset({0, 1})


def test_random_bases_values():
    bases = generate_random_bases(100, seed=1)
    assert len(bases) == 100
    assert set(bases).issubset({"Z", "X"})


def test_reproducibility_same_seed():
    a = generate_random_bits(50, seed=7)
    b = generate_random_bits(50, seed=7)
    assert a == b


def test_different_seeds_differ():
    a = generate_random_bits(200, seed=1)
    b = generate_random_bits(200, seed=2)
    assert a != b


def test_basis_distribution_is_roughly_uniform():
    bases = generate_random_bases(2000, seed=3)
    z = bases.count("Z")
    # Expect roughly half; allow a generous +-8% statistical band.
    assert 0.42 < z / len(bases) < 0.58


def test_alice_class_generates_all():
    alice = Alice(num_qubits=64, seed=42)
    alice.generate_all()
    assert len(alice.bits) == 64
    assert len(alice.bases) == 64


def test_prepare_states_returns_circuits():
    alice = Alice(num_qubits=8, seed=1)
    alice.generate_all()
    circuits = alice.prepare_states()
    assert len(circuits) == 8
    for qc in circuits:
        assert qc.num_qubits == 1


def test_prepare_before_generate_raises():
    alice = Alice(num_qubits=4, seed=1)
    with pytest.raises(ValueError):
        alice.prepare_states()
