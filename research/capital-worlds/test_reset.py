"""Check policies by exhaustive contracts and quantities by identities."""

from fractions import Fraction as Q
from itertools import product

import pytest
from reset import OUT, build, cutoffs, evaluate, repriced, valuation

from data.evidence import read


def test_choices():
    data = build()
    assert data == read(OUT)
    assert data["grid"]["wrong"] == [526, 159, 684]
    assert data["probe"]["1/2"]["actions"] == ["wait"]
    assert data["deterministicMean"]["actions"] == ["prepare"]
    assert data["physical"]["free"]["actions"] == ["prepare"]
    assert data["physical"]["noLead"]["actions"] == ["wait"]
    assert data["physical"]["stillScarce"]["actions"] == ["wait"]
    for p, v in data["deflation"].items():
        for stock, base, change, ppm in v.values():
            assert Q(change) == stock * (1 - Q(p))
            assert abs(1000000 * Q(change) / base - ppm) <= Q(1, 2)


def test_thresholds():
    x, y, z, w = cutoffs()
    assert x < y < z
    assert set(valuation(x)["actions"]) == {"finish", "wait"}
    assert set(valuation(z)["actions"]) == {"prepare", "wait"}
    assert Q(valuation(y)["ceiling"]) == w < 70
    for i in range(501):
        p = Q(i, 500)
        r = valuation(p)
        assert Q(r["ceiling"]) >= w
        assert (Q(r["ceiling"]) > 70) == (p < x or p > z)
        assert Q(r["premium"]) == 57 + 19 * p


def test_contingent_choices():
    policies = list(product([0, 1], repeat=2))
    n = 0
    for first, h, p, k in product(range(-3, 4), range(-3, 7), range(6), range(6)):
        state = [(Q(p, 5), first), (1 - Q(p, 5), h)]
        r = evaluate(state, 2, 3, k)

        def choose(cost, state=state):
            return max(
                sum(q * (x - cost) * a for (q, x), a in zip(state, policy, strict=True))
                for policy in policies
            )

        low, high = choose(0), choose(k)
        assert list(map(Q, r["payoffs"])) == [-1, low - 3, high]
        assert Q(r["premium"]) == low - high
        assert Q(r["ceiling"]) == max(2, low) - high
        n += 1
    assert n == 2520


def test_domain():
    for bad in ([], [(Q(1, 2), 0)], [(-1, 2), (2, 3)]):
        with pytest.raises(ValueError):
            evaluate(bad, 1, 1, 1)
    with pytest.raises(ValueError):
        repriced(11, 10, Q(1, 2))
    with pytest.raises(ValueError):
        cutoffs(lost=0)
    with pytest.raises(ValueError):
        valuation(-1)
