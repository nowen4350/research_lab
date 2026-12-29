"""Stock balance, crop mixing and published residual checks."""

import json
from itertools import combinations

import pytest
from soy_balance import crop, source_interval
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


def test_all_reported_pairs_and_separate_stock_accounts():
    v = json.loads((HERE / "soy-balance.json").read_bytes())
    assert len(v["books"]) == 12
    for key, (a, b) in v["books"].items():
        tolerance = int(key == "CONAB")
        for p, m, u, q, x, s, _o in (a, b):
            assert 0 <= q <= u and abs(p + m - u - x - s) <= tolerance
        if a[-1] is not None:
            assert abs(a[-1] + a[-2] - b[-1]) <= tolerance
    assert v["books"]["CH2025"][1][-2] < 0 < v["books"]["CASDE25"][1][-2]
    assert v["Brazil"]["survey_annual_stock_changes"]["2025"] < 0 < v["books"]["CONAB"][1][-2]
