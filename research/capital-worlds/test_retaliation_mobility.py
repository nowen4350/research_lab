"""Cancellation, full missing-data extremes and duplicated reporting."""

from fractions import Fraction as F
from itertools import product

import pytest
from retaliation_mobility import CN, US, agree, limits, measured, support


def row(kg, estimated=False):
    return dict(
        netWgt=kg,
        primaryValue=150000,
        isNetWgtEstimated=estimated,
        isReported=True,
        isAggregate=False,
    )


def test_repeated_absence_and_change():
    x = {(CN, 2024, "a", US): row(15000)}
    check = agree(x, x, {"a"}, [2024])
    assert check["repeated"] == check["repeated_absence"] == 1
    for v in ({}, {(CN, 2024, "a", US): row(15000, True)}):
        with pytest.raises(ValueError, match="disagree"):
            agree(x, v, {"a"}, [2024])


def test_loss_and_partial_are_distinct():
    d = {
        (CN, y, "a", i): row(kg)
        for y, i, kg in [(2023, 0, 20000), (2023, US, 10000), (2024, 0, 18000), (2024, US, 7000)]
    }
    assert measured(d, "a", 2023, "main") == (1, 0, F(3, 10), F(1, 10))
    d[CN, 2024, "a", 0] = row(20000, True)
    assert measured(d, "a", 2023, "unestimated") is None
    assert measured(d, "a", 2023, "main") == (1, 1, F(3, 10), F(3, 10))
    assert measured(d, "a", 2024, "main") is None


def test_bounds_against_all_extremes():
    bill = {"a": 20, "b": 30, "c": 50, "d": 10}
    scores = {"a": (1, 0, F(1, 2), 0), "b": None, "c": None, "d": (1, 1, F(4, 5), F(4, 5))}
    estimates = limits(bill, scores, {"a", "b"}, {"c", "d"})
    for j, interval in enumerate(estimates):
        raw = [
            10 * scores["d"][j] - 20 * scores["a"][j] + 50 * x - 30 * y
            for x, y in product((0, 1), repeat=2)
        ]
        assert interval == (min(raw), max(raw))
    with pytest.raises(ValueError, match="changed"):
        limits(bill, scores, {"b"}, {"b"})


def test_common_unknown_cancels_and_single_switch_bound_differs():
    bill = {"a": 9000, "b": 700, "c": 300, "d": 500}
    known = {"a": None, "b": (1, 0, F(1, 2), F(0)), "c": (0, 0, 0, 0), "d": (1, 1, 1, 1)}
    event = {"main": {2023: known, 2024: known}}
    out = support(
        bill, ("a", "b", "c"), [("a", "b", "d"), ("a", "c", "d")], event, {"a", "b", "c"}, bill, 700
    )
    assert out["movable"] == 2 and out["ever_share"] == 0.1 and out["one_share"] == 0.07
    assert out["observed_loss_share"] == 1 and out["all_manufacturing_loss_share"] == 0.5
    assert out["main"]["comparable"] == out["main"]["unseen_comparable"] == 2
    assert out["main"]["later"]["loss"] == [1, 1, 0]
    assert out["main"]["later"]["joint"] == [2, 0, 0]
