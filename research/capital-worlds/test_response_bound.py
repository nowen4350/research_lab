"""Test the continuum bound directly against alternative parameter choices."""

import json
from fractions import Fraction as Q
from itertools import product

import pytest
from response_bound import RESULTS, S, attained, ceiling, certificate, comparisons, validate


def brute(pairs, x, price, high, *, perturb=False):
    # Direct expected payoffs under a shared cost threshold.
    t = 1 / x if high else x
    reward = price if high else price / t
    score = 0
    for c, a, b, u, v, w in pairs:

        def final(n, z):
            return (reward * S - Q(2 * n, 5)) * min(1, t * z / S)

        if perturb:
            left = max(final(a + 1, u + d) for d in (-1, 1))
            right = min(final(b - 1, v + d) for d in (-1, 1))
            gap = c + 2002 + left - right
        else:
            gap = c + final(a, u) - final(b, v)
        score += w * (gap >= 0)
    return score


def test_unbounded_and_saturated():
    pairs = [
        (c * S // 7, a * S // 5, b * S // 4, u * S // 8, v * S // 8, 2 + i % 3)
        for i, (c, a, b, u, v) in enumerate(product((-2, 0, 1), (-4, 2), (0, 1), (2, 5), (2, 4, 7)))
    ]
    cases = 0
    for high in (False, True):
        for lo in range(8):
            for padded in (False, True):
                top = ceiling(pairs, high, lo * S // 8, (lo + 1) * S // 8, padded=padded)
                for offset in (1, 2, 4):
                    x = Q(lo * 4 + offset, 32)
                    for price in [0, Q(1, 4), Q(5, 2), 10**16]:
                        assert brute(pairs, x, price, high, perturb=padded) <= top
                        cases += 1
    assert cases == 384


def test_exact_sweep_with_opposing_rays():
    # At the crossing both ties must receive full credit in the upper bound.
    p = (0, S // 2, 0, S // 2, S // 4, 7)
    reversed_pair = (0, 0, S // 2, S // 4, S // 2, 11)
    pairs = [p, reversed_pair, (0, 0, 0, S // 2, S // 2, 5)]
    assert ceiling(pairs, False, S, S, padded=False) == 23
    assert attained(pairs, Q(2, 5), Q(2, 5)) == 23
    with pytest.raises(ValueError):
        attained(pairs, Q(0), Q(1))


def test_corner_oracle():
    # Enumerate every intersection with zero, evaluate the original
    # comparison at all four possible x coordinates for that price.
    pairs = [
        (i * S // 8, (i - 1) * S // 4, (2 - i) * S // 5, u * S // 8, v * S // 8, 17 + u)
        for u, v in ((2, 2), (1, 7), (6, 1), (4, 6))
        for i in (-2, -1, 0, 1, 2)
    ]
    for high in [False, True]:
        for k in range(1, 7):
            lo, hi = Q(k, 8), Q(k + 2, 8)
            lines = []
            prices = {Q(0)}
            for c, a, b, u, v, w in pairs:
                knots = {lo, hi}
                if high:
                    knots.update(x for x in [Q(u, S), Q(v, S)] if lo <= x <= hi)
                options = []
                for x in knots:
                    t = 1 / x if high else x
                    p = min(1, t * u / S)
                    q = min(1, t * v / S)
                    slope = S * (p - q) if high else S * (p - q) / t
                    base = c - Q(2, 5) * (a * p - b * q)
                    if slope and -base / slope >= 0:
                        prices.add(-base / slope)
                    options.append((base, slope))
                lines.append((w, options))
            best = max(
                sum(w for w, opts in lines if max(a + b * z for a, b in opts) >= 0) for z in prices
            )
            assert best == ceiling(pairs, high, k * S // 8, (k + 2) * S // 8, padded=False)


def test_duplicated_codes_and_omitted_corners():
    row = {"hs": "123456", "net": 0, "v": 0.5, "scores": {"control": 0}}
    with pytest.raises(ValueError, match="Duplicated"):
        comparisons([[(True, row), (False, row)]])
    with pytest.raises(ValueError):
        comparisons([[(False, row)]])
    with pytest.raises(ValueError):
        ceiling([], False, 0, S)
    with pytest.raises(ValueError):
        certificate([(S, 0, 0, S // 2, S // 2, 1)], 1, Q(1, 2))


def test_public_cover():
    summary = json.loads(RESULTS.read_bytes())
    validate(summary)
    assert sum(r["pairs"] for r in summary.values()) == 25515
    for label in summary:
        bad = json.loads(RESULTS.read_bytes())
        bad[label]["cells"][0][2] -= 1
        with pytest.raises(ValueError):
            validate(bad)
        bad = json.loads(RESULTS.read_bytes())
        bad[label]["upper"] = "0"
        with pytest.raises(ValueError):
            validate(bad)
