"""Tests for the Qiskit circuit construction module."""

import numpy as np
import pytest
from qiskit.quantum_info import Statevector

from quantum_circuits import (
    build_state_preparation_circuit,
    build_measurement_circuit,
    build_transmission_circuit,
    build_all_four_states,
    apply_encoding,
)


def _gate_names(qc):
    return [inst.operation.name for inst in qc.data]


def test_z0_has_no_gate():
    qc = build_state_preparation_circuit(0, "Z")
    assert qc.num_qubits == 1
    assert "x" not in _gate_names(qc)
    assert "h" not in _gate_names(qc)


def test_z1_applies_x_gate():
    qc = build_state_preparation_circuit(1, "Z")
    assert "x" in _gate_names(qc)


def test_x0_applies_only_hadamard():
    qc = build_state_preparation_circuit(0, "X")
    names = _gate_names(qc)
    assert "h" in names
    assert "x" not in names


def test_x1_applies_x_then_h():
    qc = build_state_preparation_circuit(1, "X")
    names = _gate_names(qc)
    assert "x" in names and "h" in names
    assert names.index("x") < names.index("h")


def test_four_states_statevectors():
    expected = {
        ("Z", 0): np.array([1, 0]),
        ("Z", 1): np.array([0, 1]),
        ("X", 0): np.array([1, 1]) / np.sqrt(2),
        ("X", 1): np.array([1, -1]) / np.sqrt(2),
    }
    for (basis, bit), target in expected.items():
        sv = np.asarray(Statevector(build_state_preparation_circuit(bit, basis)).data)
        assert np.allclose(sv, target, atol=1e-8), f"state {basis}{bit} mismatch"


def test_build_all_four_states_length():
    assert len(build_all_four_states()) == 4


def test_measurement_circuit_has_measure():
    qc = build_measurement_circuit(1, "Z", "Z")
    assert "measure" in _gate_names(qc)


def test_transmission_circuit_without_eve():
    qc = build_transmission_circuit(1, "Z", "Z")
    assert qc.num_qubits == 1
    assert "measure" in _gate_names(qc)
    # Only one classical register (Bob) when Eve is absent.
    assert len(qc.cregs) == 1


def test_transmission_circuit_with_eve_has_two_measurements():
    qc = build_transmission_circuit(0, "Z", "Z", eve_basis="X")
    names = _gate_names(qc)
    assert names.count("measure") == 2          # Eve + Bob
    assert "reset" in names                      # Eve resets and resends
    assert len(qc.cregs) == 2                    # Eve + Bob classical registers


def test_invalid_basis_raises():
    qc = build_state_preparation_circuit(0, "Z")
    with pytest.raises(ValueError):
        apply_encoding(qc, 0, "Q", 0)
