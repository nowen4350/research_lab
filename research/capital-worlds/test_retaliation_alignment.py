"""Exact calendar offsets including year changes."""

import pytest
from retaliation_arrivals import month_test
from retaliation_dispatch import PERIODS, calendar, previous


def test_lags_and_year_edges():
    assert previous(202501, 1) == 202412
    assert previous(202402, 3) == 202311
    assert previous(202405, 0) == 202405
    with pytest.raises(ValueError):
        previous(202413, 2)
    with pytest.raises(ValueError):
        previous(202303, -1)
    x = calendar(["k"], {("k", 202211): 8, ("k", 202212): 13, ("k", 202301): 17})
    assert [r["k"][0] for r in x.values()] == [34, 26, 16, 0, 21, 8]
    assert x["same"]["k"][1] == 0
    assert x["two"]["k"][2] == 34


def test_year_two_targets_never_pick_the_shift():
    months = {("a", t): i + 1 for i, t in enumerate([202210, 202211, 202212, *PERIODS])}
    x = calendar(["a"], months)
    y = {("a", t): x["two"]["a"][i] / 2 for i, t in enumerate(PERIODS[:24])}
    a = month_test(x, y, ["a"])
    assert a["picked"] == "two" and a["2024"]["improved"]
    assert a["2024"]["methods"]["two"]["absolute"] == 0
    cutoff = a["correction_threshold_kg"]
    assert cutoff > 0 and month_test(x, y, ["a"], cutoff)["picked"] is None
    assert month_test(x, y, ["a"], cutoff - 1)["picked"] == "two"
    for i, t in enumerate(PERIODS[12:24], 12):
        y["a", t] = x["same"]["a"][i] / 2
    b = month_test(x, y, ["a"])
    assert b["picked"] == "two" and not b["2024"]["improved"]
    assert b["2024"]["omit_month"][1] < 0
    del y["a", 202401]
    with pytest.raises(ValueError, match="Incomplete"):
        month_test(x, y, ["a"])


def test_ties_retain_no_shift_and_zero_imports_fail():
    y = {("b", t): 10 for t in [202210, 202211, 202212, *PERIODS]}
    x = calendar(["b"], y)
    assert month_test(x, y, ["b"])["picked"] == "same"
    y["b", 202310] = 0
    with pytest.raises(ValueError, match="positive"):
        month_test(x, y, ["b"])


def test_opposing_corrections_can_change_the_lag():
    x = calendar(["a"], {("a", t): i + 10 for i, t in enumerate(PERIODS)})
    y = {("a", t): x["same"]["a"][i] / 2 for i, t in enumerate(PERIODS[:24])}
    assert month_test(x, y, ["a"], 1)["picked"] == "same"
    assert month_test(x, y, ["a"], 100)["picked"] is None
    with pytest.raises(ValueError):
        month_test(x, y, ["a"], -1)
