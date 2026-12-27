import itertools

import pytest

from research.leverage.oceans import PROBS, bracket, calculate


def test_brackets_against_discrete_cdfs():
    for samples in itertools.combinations_with_replacement(range(3), 20):
        years = [samples[p // 5 - 1] for p in PROBS]
        for t in range(-1, 4):
            lo, hi = bracket(years, t)
            assert lo <= sum(s <= t for s in samples) * 5 <= hi


def test_malformed():
    for years in ([], [2030] * 4, [2040, 2030, 2041, 2042, 2043]):
        with pytest.raises(ValueError):
            bracket(years, 2035)


def test_events():
    r = calculate()
    assert r["ar6_before_2100_abrupt_amoc_collapse_probability"] is None
    assert r["outer_brackets_percent"]["area_extent"]["2035"] == [5, 20]
    assert r["outer_brackets_percent"]["area_thickness"]["2035"] == [50, 80]
    assert r["portmann_ssp245_amoc_slowdown_pct_90_interval"] == [43, 59]
