"""Compare the linear scan against every reachable level and every cyclic interval."""

from itertools import product

import pytest
from dd_hours import HERE, from_months, ideal, read, serve, verify


def possible(delta, cap):
    """Allow arbitrary dumping at every step. Try each start with integer storage."""
    for initial in range(cap + 1):
        states = {initial}
        for x in delta:
            states = {j for i in states for j in range(min(i + x, cap) + 1)}
        if initial in states:
            return True
    return False


def test_exhaustive():
    checked = 0
    for n in range(1, 6):
        for row in product(range(-2, 3), repeat=n):
            bound = ideal(row)
            unit_blocks = [
                dict(deficit=-x, prefix=max(0, -x), suffix=max(0, -x), inside=max(0, -x))
                for x in row
            ]
            assert from_months(unit_blocks) == (None if bound is None else bound[0])
            if sum(row) < 0:
                assert bound is None and not possible(row, 2 * n)
            else:
                need, start, length = bound
                assert need == max(
                    -sum((row * 2)[a : a + k]) for a in range(n) for k in range(n + 1)
                )
                assert -sum((row * 2)[start : start + length]) == need
                assert possible(row, need)
                assert serve(row, need) == (0, 0)
                if need:
                    assert not possible(row, need - 1)
                    assert serve(row, need - 1)[1] > 0
            checked += 1
    assert checked == 3905


def test_boundary_and_surplus():
    assert ideal([-1, 2, 1, -1]) == (2, 3, 2)
    assert ideal([-2, 8, -3]) == (5, 2, 2)
    assert ideal([-3, 0, 1, -1, 3]) == (3, 0, 1)
    assert ideal([0, 1]) == (0, 0, 0)
    assert serve([0, 1], 0) == (0, 0)
    assert serve([3, -2, -3], 4) == (1, 2)
    with pytest.raises(ValueError):
        ideal([])


def test_saved_and_units():
    r = read(HERE / "hours.json")
    verify(r)
    r["scenarios"]["individual"]["mw"]["1000"]["months"][0]["suffix"] += 1
    with pytest.raises(ValueError, match="interval size"):
        verify(r)
    r = read(HERE / "hours.json")
    r["gross_kwh"] *= 1000
    with pytest.raises(ValueError):
        verify(r)
