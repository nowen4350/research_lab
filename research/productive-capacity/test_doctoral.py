"""Disjoint training paths, rounding sensitivity and break-even conditions."""

import json
from itertools import product

import pytest
from doctoral import SAVED, possible_count, report, threshold

DATA = json.loads(SAVED.read_text())


def test_possible_count():
    for n in range(1, 81):
        for t in range(0, 1001, 13):
            feasible = [k for k in range(n + 1) if abs(2000 * k - 2 * t * n) <= n]
            if feasible:
                assert possible_count(n, t / 10) == (min(feasible), max(feasible))
            else:
                with pytest.raises(ValueError):
                    possible_count(n, t / 10)


def test_two_different_denominators():
    report(DATA)
    f = DATA["fields"]["Computer and information sciences"]
    assert f["degrees"] == 3438 and f["status"] == 2949 and f["2025"]["us"] == 2008
    assert f["2025"]["business"] < f["2023"]["business"]
    assert possible_count(2008, 54.1)[0] > possible_count(1714, 56.8)[1]


def test_occupation_examples():
    sample = DATA["occupations"]
    sums = {k: round(r["doctoral"] + r["postdoc"], 2) for k, r in sample.items()}
    assert sums["19-2012"] == 88.1 and sums["15-1221"] == 32.92
    assert sums["19-2032"] == 19.05 and sums["15-1252"] == 0
    assert sample["19-2032"]["source"] != sample["19-2012"]["source"]


def test_time_hurdle():
    for years, horizon, gap, access, rate, retain in product(
        (1, 6, 8), (1, 15), (0, 0.5), (0.5, 1), (0, 0.03), (0, 0.8, 1)
    ):
        required = threshold(years, horizon, gap, access, rate, retain)
        balance = 0
        for _ in range(years):
            balance = balance * (1 + rate) - gap
        for t in range(horizon):
            balance = balance * (1 + rate) + access * required * retain**t
        assert abs(balance) < 1e-10
    assert threshold(retain=0.8) > 1
    assert threshold(gap=0.25) == pytest.approx(threshold() / 2)
    with pytest.raises(ValueError):
        threshold(access=0)
