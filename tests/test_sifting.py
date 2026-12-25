"""Tests for basis sifting."""

import pytest

from basis_sifting import matching_indices, discarded_indices, sift_keys


def test_matching_indices():
    a = ["Z", "X", "Z", "X", "Z"]
    b = ["Z", "Z", "X", "X", "Z"]
    assert matching_indices(a, b) == [0, 3, 4]


def test_discarded_indices():
    a = ["Z", "X", "Z", "X", "Z"]
    b = ["Z", "Z", "X", "X", "Z"]
    assert discarded_indices(a, b) == [1, 2]


def test_sift_keys_basic():
    alice_bases = ["Z", "X", "Z", "Z"]
    bob_bases = ["Z", "Z", "X", "Z"]
    alice_bits = [0, 1, 1, 0]
    bob_res = [0, 0, 0, 0]
    out = sift_keys(alice_bases, bob_bases, alice_bits, bob_res)
    assert out["matching_indices"] == [0, 3]
    assert out["alice_sifted_key"] == [0, 0]
    assert out["bob_sifted_key"] == [0, 0]
    assert out["sifted_length"] == 2
    assert out["errors_in_sifted"] == 0


def test_sifting_ratio_about_half():
    import numpy as np

    rng = np.random.default_rng(0)
    alice = rng.integers(0, 2, size=4000)
    bob = rng.integers(0, 2, size=4000)
    alice_bases = ["Z" if x == 0 else "X" for x in alice]
    bob_bases = ["Z" if x == 0 else "X" for x in bob]
    out = sift_keys(alice_bases, bob_bases, [0] * 4000, [0] * 4000)
    ratio = out["sifting_ratio"]
    assert 0.46 < ratio < 0.54


def test_length_mismatch_raises():
    with pytest.raises(ValueError):
        sift_keys(["Z"], ["Z", "X"], [0], [0])
