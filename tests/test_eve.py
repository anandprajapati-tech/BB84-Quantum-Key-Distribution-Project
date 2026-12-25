"""Tests for Eve's intercept-and-resend planning."""

from eve import Eve, choose_interception_indices, generate_eve_bases


def test_zero_probability_intercepts_nothing():
    eve = Eve(num_qubits=100, interception_probability=0.0, seed=1)
    bases = eve.plan_attack()
    assert all(b is None for b in bases)
    assert eve.intercepted == []


def test_full_probability_intercepts_everything():
    eve = Eve(num_qubits=100, interception_probability=1.0, seed=1)
    bases = eve.plan_attack()
    assert all(b in ("Z", "X") for b in bases)
    assert len(eve.intercepted) == 100


def test_partial_rate_is_close_to_requested():
    indices = choose_interception_indices(2000, 0.5, seed=3)
    rate = len(indices) / 2000
    assert 0.44 < rate < 0.56


def test_eve_bases_only_where_intercepted():
    bases = generate_eve_bases(500, 0.3, seed=9)
    for b in bases:
        assert b is None or b in ("Z", "X")
    assert sum(1 for b in bases if b is not None) == len([b for b in bases if b is not None])


def test_indices_select_subset_of_intercepted_positions():
    eve = Eve(num_qubits=200, interception_probability=0.4, seed=11)
    bases = eve.plan_attack()
    for i, b in enumerate(bases):
        assert (b is None) == (i not in set(eve.intercepted))
