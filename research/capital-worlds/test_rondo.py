"""The same marginals need not identify either useful tasks or a choice of load."""

from copy import deepcopy
from itertools import product

import pytest
from rondo import DATA, LOCK, SUMMARY, decision, score, validate, views
from rondo_source import band, endpoint, totals

from data.evidence import read


def test_joint_bounds_against_tables():
    for n in range(1, 13):
        feasible = {}
        for i, j, k in product(range(n + 1), repeat=3):
            if i + j + k > n:
                continue
            for a in range(101):
                if abs((i + j) * 100 - a * n) > n / 2:
                    continue
                for b in range(101):
                    if abs((i + k) * 100 - b * n) <= n / 2:
                        feasible.setdefault((a, b), []).append(i)
        for (a, b), hits in feasible.items():
            assert band(a, b, n) == (min(hits), max(hits))
        assert band(101, 40, n) is None


def test_unknown_seed_sizes():
    # Enumerate every two-seed split of 2..12 episodes for selected rates.
    rates = (0, 20, 33, 40, 50, 67, 80, 100)
    checked = 0
    for a, b, c in product(rates, repeat=3):
        for n in range(2, 13):
            candidates = []
            for size in range(1, n):
                x = band(a, b, size)
                y = band(b, c, n - size)
                if x is not None and y is not None:
                    candidates.append((x[0] + y[0], x[1] + y[1]))
            if candidates:
                assert totals([(a, b, 0), (b, c, 0)], n) == (
                    min(r[0] for r in candidates),
                    max(r[1] for r in candidates),
                )
                checked += 1
            else:
                with pytest.raises(ValueError):
                    totals([(a, b, 0), (b, c, 0)], n)
    assert checked > 100
    with pytest.raises(ValueError):
        totals([], 2)
    with pytest.raises(ValueError):
        endpoint([(10, 10, 1)])


def test_stratification():
    assert endpoint([(100, 100, 1)] * 2 + [(0, 0, 1)] * 3) == [396, 403]
    assert endpoint([(100, 0, 1)] * 2 + [(0, 100, 1)] * 3) == [0, 5]
    assert endpoint([(40, 40, 1)] * 5) == [0, 405]


def test_rebuild_and_negative_calls():
    data = read(DATA)
    lock = read(LOCK)
    result = score(data, lock)
    assert result == read(SUMMARY)
    assert result["certificates"]["sizes"] == [96, 480, 50728, 10, 144, 19, 144]
    assert result["certificates"]["verdict"] == [2, 2, 1, 0, 4, 0, 0, 0, 0, 1]
    assert result["outcome"]["episodes"]["calls"]["ahead_fixed_at_24"] == 0
    assert result["outcome"]["goal_only"]["lower_wave"] == [48] * 4
    assert result["outcome"]["primary"]["lower_wave"] == [24] * 4
    assert all(x[5] < x[2] < x[8] for x in result["best_per_thousand"])
    assert result["passed"] == 1


def test_integrity():
    lock = read(LOCK)
    lock["predictions"][-1][2] = 0
    with pytest.raises(ValueError):
        validate(lock)
    data = read(DATA)
    for i in (1, 3):
        changed = deepcopy(data)
        changed["cells"][0][i] = -1
        with pytest.raises(ValueError):
            views(changed)
    with pytest.raises(ValueError):
        decision(views(data)["primary"], 0)
    data["cells"].append(data["cells"][0])
    with pytest.raises(ValueError):
        views(data)
