"""Tests for Bob's basis generation and measured-bit extraction."""

from bob import Bob, generate_measurement_bases, extract_measured_bits


def test_generate_measurement_bases():
    bases = generate_measurement_bases(50, seed=5)
    assert len(bases) == 50
    assert set(bases).issubset({"Z", "X"})


def test_bob_bases_are_independent_of_alice_stream():
    # Bob uses a seed offset, so his bases should not equal Alice's for the
    # same nominal seed.
    from alice import generate_random_bases

    alice_bases = generate_random_bases(100, seed=42)
    bob_bases = generate_measurement_bases(100, seed=42 + 1000)
    assert alice_bases != bob_bases


def test_compare_bases():
    bob = Bob(num_qubits=5, seed=1)
    bob.bases = ["Z", "X", "Z", "X", "Z"]
    assert bob.compare_bases(["Z", "Z", "X", "X", "Z"]) == [0, 3, 4]


def test_extract_measured_bits():
    counts = [{"0": 1}, {"1": 1}, {"0": 1}]
    assert extract_measured_bits(counts) == [0, 1, 0]


def test_extract_measured_bits_handles_empty():
    assert extract_measured_bits([{}]) == [0]
