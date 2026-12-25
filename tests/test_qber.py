"""Tests for QBER estimation and public sample verification."""

import pytest

from qber_analysis import select_sample_indices, public_sample_verification, compute_qber
from config import QBER_THRESHOLD


def test_select_sample_size():
    idx = select_sample_indices(100, 0.25, seed=1)
    assert len(idx) == 25
    assert len(set(idx)) == 25          # unique positions


def test_select_sample_empty_key():
    assert select_sample_indices(0, 0.25, seed=1) == []


def test_no_errors_gives_zero_qber_and_secure():
    key = [0, 1, 1, 0, 1, 0, 0, 1] * 10
    out = public_sample_verification(key, key, 0.25, QBER_THRESHOLD, seed=1)
    assert out["qber"] == 0.0
    assert out["secure"] is True


def test_high_errors_are_rejected():
    alice = [0] * 100
    bob = [1] * 100
    out = public_sample_verification(alice, bob, 0.25, QBER_THRESHOLD, seed=1)
    assert out["qber"] == 1.0
    assert out["secure"] is False
    assert "REJECTED" in out["verdict"]


def test_disclosed_bits_are_removed():
    alice = [0, 1, 0, 1, 0, 1, 0, 1]
    bob = list(alice)
    out = public_sample_verification(alice, bob, 0.25, QBER_THRESHOLD, seed=1)
    assert out["remaining_length"] == len(alice) - out["checked_bits"]
    # No disclosed index may appear in the remaining key.
    disclosed = set(out["sample_indices"])
    assert out["remaining_length"] == len(alice) - len(disclosed)


def test_compute_qber():
    errors, qber = compute_qber([0, 1, 1, 0], [0, 0, 1, 1])
    assert errors == 2
    assert qber == 0.5


def test_length_mismatch_raises():
    with pytest.raises(ValueError):
        compute_qber([0, 1], [0])
