"""Brute-force independent cargo matching and non-duplication checks."""

from datetime import date
from itertools import combinations, product

import pytest
from soy_shipping import CHINA, DAY, Load
from soy_transit import joint, pair, witness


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


def test_joint_shoulder_all_assignments():
    def q(year, month, n):
        t = date(year, month, 1)
        return Load(t, t, CHINA, n)

    for p, a, b, x in product(range(4), repeat=4):
        left = [q(2023, 12, p), q(2024, 1, a), q(2025, 5, 1), q(2025, 12, 1)]
        right = [q(2024, 1, b), q(2025, 5, 1), q(2026, 1, x)]
        # Optional earlier supply may meet January. All January departures must clear.
        # The last December tonne can clear in January 2026 only.
        assert joint(left, right, 0, 31) == (a <= b <= a + p and x >= 1)
    with pytest.raises(ValueError):
        joint([q(2023, 12, 4)], [q(2024, 1, 1)], 0, 60)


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
