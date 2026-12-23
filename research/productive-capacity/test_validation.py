"""Check uniform and pointwise choices against enumeration of full costs."""

from fractions import Fraction as F
from itertools import combinations_with_replacement, product

import pytest
from validation import RULES, costs, cutoff


def test_validation_example():
    lo, mid, hi = F(1, 5), F(3, 10), F(2, 5)
    assert cutoff(lo, hi, 18, 4, 2, 16) == F(8, 5)
    assert cutoff(lo, hi, 27, 2, 3, 8) == -F(4, 5)
    for p, gain in [(lo, F(8, 5)), (mid, F(17, 5)), (hi, F(26, 5))]:
        base, perfect, bill = costs(p, 10, 0)
        assert base - bill[True, False] == gain
        assert base - perfect == 20 * p
        assert min(costs(p, 10, gain)[2].values()) == base
    assert min(costs(mid, 10, 2)[2].values()) < costs(mid, 10, 2)[0]
    assert min(costs(lo, 10, 2)[2].values()) > costs(lo, 10, 2)[0]
    assert min(costs(lo, 0, 0)[2].values()) == costs(lo, 0, 0)[0]


def test_all_rules_on_rate_intervals():
    grid = [F(i, 5) for i in range(6)]
    total = 0
    for price, good, bad in product((0, 10, 20, 30), grid, grid):
        saving, extra = 30 - price, 10 + price
        coefficients = (good * saving, bad * extra, (1 - good) * saving, (1 - bad) * extra)
        margins = {}
        for p in grid:
            base, best, bill = costs(p, price, 0, good, bad)
            assert best <= min(bill.values()) <= base
            margins[p] = {rule: base - v for rule, v in bill.items()}
        for lo, hi in combinations_with_replacement(grid, 2):
            limit = cutoff(lo, hi, *coefficients)
            rates = [p for p in grid if lo <= p <= hi]
            # Fix the rule before looking at any of the possible rates.
            robust = max(min(margins[p][rule] for p in rates) for rule in RULES)
            for charge in (0, 1, 2, max(0, limit)):
                assert (charge < limit) == (charge < robust)
            total += 1
    assert total == 3024


def test_bad_inputs():
    with pytest.raises(ValueError):
        costs(F(11, 10), 0, 1)
    with pytest.raises(ValueError):
        cutoff(1, 0, 1, 2, 3, 4)
    with pytest.raises(ValueError):
        cutoff(0, 1, 1, 2, -3, 4)
