import itertools
import math
from statistics import linear_regression

import pytest

from research.leverage.iceclock import HERE, aggregate, first, fit, read, report, sufficient


def test_check_fit():
    for ys in itertools.product(range(210, 215), repeat=4):
        expected = linear_regression(range(4), ys)
        if math.isclose(
            sum((y - expected.intercept - expected.slope * i) ** 2 for i, y in enumerate(ys)),
            0,
            abs_tol=1e-10,
        ):
            with pytest.raises(ValueError):
                fit(sufficient(ys))
            continue
        level, slope, sigma = fit(sufficient(ys))
        assert sigma > 0
        assert level == pytest.approx((expected.intercept + expected.slope * 3) / 100)
        assert slope == pytest.approx(expected.slope / 100)


def test_all_joint_distributions_of_three_events_on_four_equal_outcomes():
    for states in itertools.combinations_with_replacement(range(8), 4):
        probs = [sum(bool(x & bit) for x in states) / 4 for bit in (1, 2, 4)]
        result = first(probs)
        actual = sum(x != 0 for x in states) / 4
        assert result["low"] <= actual <= result["high"]
        assert result["independent"] == pytest.approx(1 - math.prod(1 - p for p in probs))


def test_bad_dates_and_missing():
    with pytest.raises(ValueError):
        first([])
    with pytest.raises(ValueError):
        first([0.2, -0.01])
    rows = [dict(year=i, region="N", mo=9, area="2.9", extent="3.8") for i in range(1979, 2027)]
    rows[-2]["area"] = "-9999"
    with pytest.raises(ValueError, match="missing"):
        aggregate(rows)
    with pytest.raises(ValueError, match="omitted"):
        aggregate(rows[:-1])


def test_time_isolation():
    original = read(HERE / "iceclock.json")
    projected = report(original["stats"])
    assert projected == original
    actual = original["stats"]["area"]["runs"]
    assert actual[-1]["event"] is None
    assert sum(r["event"] for r in actual[:-1]) == 2
    actual[0]["event"] = None
    with pytest.raises(ValueError, match="Unresolved"):
        report(original["stats"])
