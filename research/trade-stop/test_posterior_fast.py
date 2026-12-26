from fractions import Fraction as F
from itertools import product

import pytest
from posterior import distributions, feasible
from posterior_fast import certify, counts


def test_lot_rule_and_sharp_couplings():
    w = distributions()[0]
    # Include points outside the posterior support and both edges of each cutoff.
    for k, j in product(range(22), repeat=2):
        assert feasible(k, j) == (k + j >= 11)
    low = dict.fromkeys(product(range(2, 19), repeat=2), 0)
    high = low.copy()
    for k in range(2, 19):
        high[k, 20 - k] = w[k]
        m = min(w[k], w[10 - k]) if k <= 8 else 0
        if m:
            low[k, 10 - k] = m
        low[k, k] += w[k] - m
    assert certify(low, w, True) == F(797, 969)
    assert certify(high, w, False) == 1
    with pytest.raises(ValueError, match="gap"):
        certify(high, w, True)
    with pytest.raises(ValueError, match="Marginals"):
        certify(low | {(2, 2): 1}, w, True)
    with pytest.raises(ValueError, match="mass"):
        certify(low | {(2, 2): -1}, w, True)
    del low[2, 2]
    with pytest.raises(ValueError, match="support"):
        certify(low, w, True)


def test_counter_output():
    assert counts(b"one 9 2\n", ["one"]) == {"one": (9, 2)}
    for line in (b"", b"one 0 0", b"one 9 -1", b"other 2 3", b"one 2 1\nextra 1 0"):
        with pytest.raises(ValueError):
            counts(line, ["one"])


def test_reported_fraction_matches_integer_masses():
    assert counts(b"p 1 2 0.333333", ["p"], ratio=True) == {"p": (1, 2)}
    with pytest.raises(ValueError, match="probability"):
        counts(b"p 1 2 0.35", ["p"], ratio=True)
    with pytest.raises(ValueError, match="probability"):
        counts(b"p 1 2", ["p"], ratio=True)
