"""Stock balance, crop mixing and published residual checks."""

import json
from itertools import combinations, product

import pytest
from soy_balance import absorption, crop, landed_crop, reclose, source_interval
from soy_inputs import HERE
from soy_stocks import Book, consecutive


def test_all_small_crop_partitions():
    count = 0
    for n in range(8):
        for p in range(n + 1):
            for c in range(n + 1):
                assignments = [sum(i < p for i in x) for x in combinations(range(n), c)]
                assert source_interval(p, c, n) == (min(assignments), max(assignments))
                count += 1
    assert count == 204
    with pytest.raises(ValueError):
        source_interval(3, 4, 3)


def test_balance_failure_and_unknown_opening():
    a = Book(8, 1, 3, 2, 7, -1, 2)
    b = Book(11, 0, 5, 5, 5, 1, 1)
    assert consecutive(a, b) == (a, b)
    assert reclose((a, b), [8, 11], 2) == (a, b)
    assert [x.opening for x in reclose((a, b), [7, 9], 2)] == [5, 3]
    with pytest.raises(ValueError, match="Negative stocks"):
        reclose((a, b), [8, 50], 2)
    assert crop(a, 7) == (4, 7)
    assert crop(b, 5) == (4, 5)
    for change in [dict(crush=7), dict(net=0), dict(opening=0), dict(imports=-1)]:
        with pytest.raises(ValueError):
            a._replace(**change).check()
    with pytest.raises(ValueError, match="continuity"):
        consecutive(a, a)
    with pytest.raises(ValueError):
        crop(a._replace(opening=None), 4)
    with pytest.raises(ValueError):
        crop(a, 8)


def test_carry_in_transit_cancels_across_two_calendars():
    a, b = Book(8, 0, 2, 1, 6, 0, 2), Book(9, 1, 2, 1, 8, 0, 2)
    for h0, h1, carry in product(range(5), range(6), range(3)):
        change, low, high = landed_crop(a, b, h0 + carry, h1 + carry)
        assert change == h1 - h0
        assignments = [
            y - x
            for x in range(h0 + 1)
            for y in range(h1 + 1)
            if h0 - x <= a.opening + a.imports and h1 - y <= b.opening + b.imports
        ]
        assert low <= min(assignments) <= max(assignments) <= high
        if h0 >= 2 and h1 >= 3:
            assert low == min(assignments) and high == max(assignments)
    with pytest.raises(ValueError):
        landed_crop(a, b, 7, 4)


def test_current_and_earlier_absorption_are_different():
    a = Book(2, 10, 10, 9, 1, 1, 4)
    b = Book(3, 11, 12, 10, 1, 1, 5)
    arrival = {"2025_levels": {"total": 11}, "change": {"total": 1, "Brazil": 2, "outside": 3}}
    assert absorption(b, a, arrival, -1) == [[1, -1, -2, -1], [3, 1, 0, 1]]


def test_all_reported_pairs_and_separate_stock_accounts():
    v = json.loads((HERE / "soy-balance.json").read_bytes())
    assert len(v["books"]) == 13
    for key, (a, b) in v["books"].items():
        tolerance = int(key.startswith("CONAB"))
        for p, m, u, q, x, s, _o in (a, b):
            assert 0 <= q <= u and abs(p + m - u - x - s) <= tolerance
        if a[-1] is not None:
            assert abs(a[-1] + a[-2] - b[-1]) <= tolerance
    assert v["books"]["CH2025"][1][-2] < 0 < v["books"]["CASDE25"][1][-2]
    assert v["Brazil"]["survey_annual_stock_changes"]["2025"] < 0 < v["books"]["CONAB"][1][-2]
