from itertools import combinations, permutations
from math import dist, log, pi, sqrt

import pytest
from returns import central, copies, routed, separation, strip


def test_quadrature_and_marginal():
    for radius, density in [(1, 1), (7, 0.3), (2, 5)]:
        for k in (1, 10, 40, 75, 95):
            depth = k * radius / 100
            q, w = strip(depth, radius, density)
            assert routed(q, radius, density) == pytest.approx(w)
            diff = q * 1e-6
            assert (routed(q + diff, radius, density) - routed(q - diff, radius, density)) / (
                2 * diff
            ) == pytest.approx(2 * depth, rel=1e-7)
            step = depth / 4000
            xs = [(i + 0.5) * step for i in range(4000)]
            mass = [step * 2 * density * sqrt(radius**2 - x**2) for x in xs]
            assert sum(mass) == pytest.approx(q, rel=1e-7)
            assert sum(2 * x * b for x, b in zip(xs, mass, strict=True)) == pytest.approx(
                w, rel=1e-7
            )


def test_boundaries_and_powers():
    for r in (0.1, 1, 10):
        q, w = strip(r, r)
        assert routed(q, r) / central(q) == pytest.approx(2 / pi)
        assert w == pytest.approx(4 * r**3 / 3)
    for q in (1e-8, 0.2, 13):
        assert central(2 * q) / central(q) == pytest.approx(2**1.5)
    assert routed(1e-8) / 1e-16 == pytest.approx(0.5)
    assert central(0) == routed(0) == 0
    with pytest.raises(ValueError):
        routed(2)


def test_optimal_pairing_discrete():
    # Exhaust all subsets and matchings of up to four reflected locations.
    east = [(1, 7), (2, 5), (3, -10), (4, -1)]
    west = [(-x, y) for x, y in east]
    for k in range(1, len(east) + 1):
        best = min(
            sum(dist(a, b) for a, b in zip(e, w, strict=True))
            for e in combinations(east, k)
            for w in permutations(west, k)
        )
        assert best == 2 * sum(range(1, k + 1))


def test_plant_and_input_thresholds():
    for q in (0.1, 1, 3, 14):
        f = central(q) - 2 * central(q / 2)
        assert copies(q, 1, f, 7, 1) == pytest.approx(copies(q, 2, f, 7, 1))
        for i in range(1, 101):
            x = q * i / 101
            assert central(x) + central(q - x) >= 2 * central(q / 2) - 1e-10
    assert [min(range(1, 40), key=lambda n: copies(1, n, f, 0, 1)) for f in (0.4, 0.2)] == [1, 2]
    assert separation(0.5) == pytest.approx(2 * log(2))
    assert separation(0.001) > separation(0.01) > separation(0.5)
    with pytest.raises(ValueError):
        separation(0)
