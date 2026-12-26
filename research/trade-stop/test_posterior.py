from fractions import Fraction as F
from itertools import combinations
from math import comb

import pytest
from posterior import distributions, draws, exact, feasible, update


def test_without_replacement():
    # Enumerate which two out of five lots were checked and compare the likelihood.
    chances = [
        sum(sum(i < k for i in pair) == 1 for pair in combinations(range(5), 2)) for k in range(6)
    ]
    assert update([1] * 6, 5, 2, 1) == chances
    with pytest.raises(ValueError, match="zero prior"):
        update([1, 0, 0], 2, 1, 1)
    with pytest.raises(ValueError, match="Invalid audit"):
        update([1, 1], 1, 1, 2)
    with pytest.raises(ValueError, match="draw"):
        list(draws(0, 42))


def test_support_and_marginals():
    w, base, tilted = distributions()
    assert w == w[::-1] and sum(w) == comb(21, 5)
    assert [i for i, v in enumerate(w) if v] == list(range(2, 19))
    assert tilted == [v * 2**i for i, v in enumerate(base)]
    assert list(draws(100, 42)) == list(draws(100, 42))
    for k, j, x, y in draws(1000, 42):
        assert w[k] and w[j] and base[x] and tilted[y]


def test_analytical_limits():
    for k in range(21):
        assert feasible(k, 0) == (k >= 11)
        assert feasible(k, k) == (k >= 6)
        assert feasible(k, 20 - k)
    result = exact()
    assert result["copper"] == F(1018, 2261)
    assert result["together"] < result["independent"] < result["opposite"] == 1
    assert result["tilted"] < F(1, 2) < result["signers"]
