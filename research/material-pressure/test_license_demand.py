from fractions import Fraction as Q
from itertools import product

import license_demand as ld
import pytest


def test_half_unit_enumeration():
    cases = 0
    for s, b in product(range(11), range(6)):
        for r in range(s + 1):
            for u in range(s - r + 1):
                x = max(i for i in range(2 * s + 1) if i <= b + u and i + 2 * u + 2 * r <= 2 * s)
                assert ld.capacity(s, u, b, r) == Q(x, 2)
                cases += 1
    assert cases == 1716


def test_robust_interval_and_extreme_expected_values():
    comparisons = 0
    for low, high in product(range(8), repeat=2):
        for mu in range(low, high + 1):
            for b in (0, 4, 8):
                ref = ld.enumerate_mean(8, low, mu, high, b, later=1)
                assert tuple(ref["bounds"]) == ld.mean_bounds(8, low, mu, high, b, later=1)
                comparisons += 1
    assert comparisons == 360
    assert ld.mean_bounds(120, 54, 80, 108) == (12, Q(178, 9), 40)


def test_shared_multiplier_and_demand():
    count = 0
    for d, b, r in product(range(18), range(4), range(3)):
        prev = 0
        for z in (1, Q(7, 6), Q(9, 5), 2, 5):
            _, _, v = ld.effective(20, d, z, z, b, r)
            assert v == min(Q(z * b + d, 2), z * (20 - r) - d)
            assert prev <= v
            prev = v
            count += 1
    assert count == 1080


def test_ceiling_without_permission_is_not_a_sale():
    assert ld.accepted(120, 80, 80, 0, 40) == 0
    assert ld.accepted(120, 80, 80, 40, 0) == 0
    assert ld.accepted(120, 80, 80, 40, 50) == 40
    assert ld.accepted(120, 80, 9, 40, 50) == 9
    with pytest.raises(ValueError):
        ld.capacity(120, 90, 0, 31)
    with pytest.raises(ValueError):
        ld.mean_bounds(120, 54, 52, 108)
    with pytest.raises(ValueError):
        ld.effective(120, 10, 0, 1)
