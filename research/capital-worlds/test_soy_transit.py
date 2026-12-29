"""Brute-force independent cargo matching and non-duplication checks."""

from datetime import date
from itertools import combinations, product

import pytest
from soy_shipping import CHINA, DAY, Load
from soy_transit import pair, witness


def test_disjoint_small_dates():
    origin = date(2025, 1, 1)

    def mass(t, q):
        d = origin + t * DAY
        return Load(d, d, CHINA, q)

    cases = 0
    for seq in product(range(2), repeat=6):
        left = [mass(2 * i, n) for i, n in enumerate(seq[:3])]
        right = [mass(2 * i + 1, n) for i, n in enumerate(seq[3:])]
        for a, b in ((0, 0), (0, 1), (0, 3), (2, 4), (0, 6)):
            edges = [
                (i, j)
                for i, s in enumerate(left)
                for j, r in enumerate(right)
                if s.kg and r.kg and a <= (r.first - s.last).days <= b
            ]
            best = max(
                n
                for n in range(4)
                for choice in combinations(edges, n)
                if len({e[0] for e in choice}) == len({e[1] for e in choice}) == n
            )
            assert pair(left, right, a, b) == best
            cases += 1
    assert cases == 320


def test_day_boundaries_and_shared_supply():
    d = date(2025, 4, 30)
    x = Load(d, d + DAY, CHINA, 5000)
    y = Load(d + 2 * DAY, d + 5 * DAY, CHINA, 3000)
    z = Load(d + 6 * DAY, d + 7 * DAY, CHINA, 4000)
    assert pair([x], [y], 0, 0) == 0 and pair([x], [y], 1, 1) == 3000
    assert pair([x], [y, z], 0, 6) == 5000
    assert witness([x], [y, z], 6)[2:] == [7, 5, 2]
    with pytest.raises(ValueError):
        pair([x, x], [y], 0, 2)
    with pytest.raises(ValueError):
        pair([x], [y], 5, 3)
