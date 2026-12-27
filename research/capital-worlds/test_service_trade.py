"""Independent checks on the CES household and export incentives."""

from fractions import Fraction as Q
from itertools import product

import pytest
from scope_signals import TABLE, bounds, mixture, posterior
from service_trade import (
    SCALES,
    game,
    income,
    inputs,
    payoff,
    response,
    scale,
    shares,
    summarize,
    utility,
)


def test_two_households():
    n = 0
    for k in SCALES:
        k = Q(k)
        p = 1 / k**2
        for a, b in product(range(5), repeat=2):
            s, t = Q(a, 4), Q(b, 4)
            total = p * k * s + t
            value = income(k, 1, k * s, t)
            assert value == utility(k, 1) * total / (p * k + 1)
            assert value + income(k, 1, k * (1 - s), 1 - t) == utility(k, 1)
            for r in range(21):
                x = total * r / (20 * p)
                y = total - p * x
                if x + y:
                    assert utility(x, y) <= value
                    n += 1
    assert n == 4032


def test_vectors():
    z = summarize()
    assert len(z["ownership"]) == 18
    for key, s, t in shares(inputs()):
        for j, k in enumerate(SCALES):
            cap, z, base, full, other, a, b, gain, excess, loss = game(k, s, t)
            assert cap >= z and gain >= 0 and excess >= 0 and loss == excess - gain
            assert a + b == utility(z, 1)
            assert scale(s, t, k, Q(1, 2)) == [
                round(10**6 * Q(1, k * k)),
                round(10**6 * (full + other)),
                round(10**6 * full / base),
                round(10**6 * other / (1 - base)),
            ]
            assert scale(s, t, k, Q(1))[2] == round(10**6 * float(k) ** 0.5)
            if key.endswith("11") and j == 4:
                assert full < a < base and excess > 16 * gain > 0


def test_against_all_small_deviations():
    count = 0
    for i, j, u, v in product(range(4), repeat=4):
        if not (u + v and i + u and j + v):
            continue
        a, b = response(*map(Q, (i, j, u, v)))
        top = income(u + a, v + b, a, b)
        for x, y in product(range(i + 1), range(j + 1)):
            if (u + x) * (v + y):
                assert income(Q(u + x), Q(v + y), Q(x), Q(y)) <= top
                count += 1
    assert count > 1100


def test_compensation_and_timing():
    b, d, q, ax, ay, dx, dy, ba, da = map(lambda v: Q(v, 10**9), payoff())
    assert da < Q(1, 3) < d < Q(7, 20)
    assert ba == Q(9, 64)
    assert abs(ax + ay - Q(8, 5)) <= Q(1, 10**9)
    for i in range(1, 4001):
        x = Q(i, 1000)
        assert income(x, 1, x, b) <= dx + Q(2, 10**9)
        assert income(x, 1, x, 0) <= Q(1, 2)
        if x <= 1:
            assert income(4, x, 0, x) <= dy
    assert abs(income(q, 1, q, b) - dx) <= Q(2, 10**9)
    assert abs((1 - d) * dx + d / 2 - ax) < Q(2, 10**9)
    assert abs((1 - d) * dy + d / 2 - ay) < Q(2, 10**9)
    assert income(Q(4), Q(1), Q(4), ba) == Q(1, 2)
    assert abs((1 - da) * dy + da / 2 - (1 - ba) * dy) < Q(1, 10**9)


def test_limits():
    for arg in ((0, 1, 1, 0), (1, 1, 2, 0)):
        with pytest.raises(ValueError):
            income(*arg)
    with pytest.raises(ValueError):
        response(1, 1, 0, 0)
    with pytest.raises(ValueError):
        game(2, Q(1, 2), Q(1, 2))


def test_forecast_sets():
    tested = 0
    for a in range(51):
        for b in range(51 - a):
            weights = [Q(a, 50), Q(b, 50), Q(50 - a - b, 50)]
            i, m, _, y, w = mixture(TABLE, weights)
            assert i == 9 and posterior(m, -w) == weights
            lo, hi = bounds(m)
            assert lo <= y <= hi
            assert 27 * y == 168 - 40 * m - 191 * w
            tested += 1
    assert tested == 1326
    assert posterior(23, 9) is None
    assert bounds(15) == [-16, Q(111, 5)]
    with pytest.raises(ValueError):
        mixture(TABLE, [Q(-1), Q(2), 0])
    with pytest.raises(ValueError):
        bounds(19)
