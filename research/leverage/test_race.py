import itertools
from dataclasses import replace
from datetime import date
from fractions import Fraction

import pytest

from research.leverage.forecast_scores import Prediction, Target, compare
from research.leverage.race import (
    HERE,
    added,
    lean_check,
    price_rows,
    rank,
    read,
    report,
    threshold,
)


def test_archive_aggregates():
    x = read(HERE / "race.json")
    assert report(x["inputs"]) == x
    lean_check(x)
    assert x["price_test"]["both"]["flat_wins"] == 9
    assert sum(r["score"]["status"] == "pending" for r in x["price_cases"]) == 10
    assert x["taiwan"]["2027"]["flat_hazard"] == pytest.approx(0.049376)
    assert x["taiwan"]["2029"]["status"] == "fitted"
    assert x["taiwan"]["2035"]["status"] == "missing"
    assert x["industrial"]["two_vintages"]["elsewhere"] == -2214


def test_weight_switch():
    x = read(HERE / "race.json")["inputs"]
    pairs = x["pairs_tenths"]
    w = x["weights_bp"]
    m = rank(pairs, w)

    def lowest(k):
        results = []
        for i, j in itertools.product(range(8), repeat=2):
            if w[i] < k:
                continue
            v = w.copy()
            v[i] -= k
            v[j] += k
            results.append(sum(a * (b - c) for a, (b, c) in zip(v, pairs, strict=True)))
        return min(results)

    k = m["smallest_strict_reversal_bp"]
    assert lowest(k - 1) == 649
    assert lowest(k) == -282
    assert lowest(m["robust_last_positive_bp"]) > 10000
    assert lowest(m["robust_first_negative_bp"]) < -10000
    with pytest.raises(ValueError):
        rank(pairs, w[:-1])


def test_interval_against_integer_bases():
    for n in [102, 310, 845, 1904]:
        for percentage in [11, 12, 20]:
            fits = [
                n - i
                for i in range(1, n)
                if abs(Fraction(100 * (n - i), i) - percentage) <= Fraction(1, 2)
            ]
            assert added(n, percentage) == [min(fits), max(fits)]


def test_no_leakage():
    t = Target("new orders", "fraction", date(2026, 1, 1), date(2027, 12, 31), "brier")
    now = date(2026, 12, 27)
    a = Prediction(t, now, 0.1)
    b = Prediction(t, now, 0.45)
    assert compare(a, b, now, None)["status"] == "pending"
    assert compare(a, replace(b, value=None), now, None)["status"] == "missing"
    with pytest.raises(ValueError):
        compare(a, b, now, True, observed_on=now)
    with pytest.raises(ValueError):
        compare(a, replace(b, as_of=date(2027, 1, 1)), now, None)
    assert compare(a, b, now, False, observed_on=date(2028, 1, 1))["improvement"] == 0.1925
    for changed in [
        replace(t, event="shipments"),
        replace(t, unit="percent"),
        replace(t, end=date(2028, 1, 1)),
        replace(t, metric="absolute"),
    ]:
        with pytest.raises(ValueError):
            compare(a, replace(b, target=changed), now, None)
    for bad in [-1, 1.01, float("nan")]:
        with pytest.raises(ValueError):
            compare(a, replace(b, value=bad), now, None)


def test_prices_and_thresholds():
    data = read(HERE / "race.json")["inputs"]["prices"]
    data["2024"]["Gold"][0] = "$/oz"
    with pytest.raises(ValueError):
        price_rows(data)
    assert threshold(0.25, 0.10) == 0.4
    assert threshold(0.05, 0.10) is None
    with pytest.raises(ValueError):
        threshold(0, 0.5)
