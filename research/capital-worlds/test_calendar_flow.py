"""Enumerated timing games, real summary identities and deliberately broken inputs."""

import json
from collections import Counter
from datetime import date
from fractions import Fraction as F
from itertools import product

import pytest
from calendar_flow import (
    HERE,
    actual,
    bins,
    by_month,
    call,
    check,
    confirm,
    daily_ledger,
    edge,
    envelope,
    largest_shift,
    windows,
)
from soy_shipping import Load


def test_envelope_exhaustive():
    # Independent grids contain both endpoint schedules, even when drift + spread > 1.
    n = 4
    comparisons = 0
    for d, h in product(range(n + 1), repeat=2):
        choices = [
            (i, j, k, m)
            for i, j, k, m in product(range(n + 1), repeat=4)
            if abs(i - j) <= h and abs(k - m) <= h and abs(i - k) <= d and abs(j - m) <= d
        ]
        for a, b, c, e in product(range(3), repeat=4):
            values = [b * k + e * m - a * i - c * j for i, j, k, m in choices]
            r = edge([(a, b), (c, e)])
            lower, upper = envelope(-7, [r], F(d, n), F(h, n))
            assert (lower, upper) == (F(min(values), n) - 7, F(max(values), n) - 7)
            comparisons += 1
    assert comparisons == 2025


def test_swaps_widen_calendar():
    r = edge([(60, 0), (0, 60)])
    assert envelope(0, [r], 0, 0) == (0, 0)
    assert envelope(0, [r], 0, 1) == (-60, 60)
    assert envelope(0, [r], F(1, 5), F(1, 2)) == (-42, 42)


def test_bounds_fail_closed():
    with pytest.raises(ValueError, match="Negative"):
        edge([(-1, 3)])
    for d, h in ((2, 0), (-1, 0), (0, 2), (0, -1)):
        with pytest.raises(ValueError, match="Timing"):
            envelope(0, [], d, h)
    with pytest.raises(ValueError, match="Empty"):
        call(2, 1)
    assert call(-1, 0) == "open"
    assert call(0, 1) == "flat_up"


def test_windows_are_paired_and_inclusive():
    spans = list(windows())
    assert len(set(spans)) == len(spans) == 558
    for start, end in spans:
        assert (end - start).days == 179
        assert (end.replace(year=end.year - 1) - start.replace(year=start.year - 1)).days == 179
        pieces = list(bins(start, end))
        assert sum(k for _, k, _ in pieces) == 180
        assert len([m for m, k, n in pieces if k < n]) <= 2
    assert (date(2025, 3, 10), date(2025, 9, 5)) in spans
    assert list(bins(date(2025, 3, 10), date(2025, 9, 5)))[::6] == [(3, 22, 31), (9, 5, 30)]


def test_zero_route_is_free():
    a, b = date(2025, 3, 10), date(2025, 9, 5)
    market = {(y, m): Counter() for y in (2024, 2025) for m in (3, 9)}
    market[2024, 3]["China"] = 80
    market[2025, 3]["other"] = 80
    rows = [{3: Counter(China=80), 9: Counter()}, {3: Counter(), 9: Counter()}]
    assert largest_shift(market, rows, a, b, "total") == 1
    assert largest_shift(market, rows, a, b, "two") == 0


def test_actual_day_vs_month():
    a = date(2024, 3, 1)
    b = date(2024, 3, 31)
    c = date(2024, 4, 1)
    rows = [Load(a, a, "A", 10), Load(b, b, "A", 15), Load(c, c, "B", 5)]
    assert by_month(rows)[2024, 3] == {"A": 25}
    assert actual(daily_ledger(rows), b, c) == {3: {"A": 15}, 4: {"B": 5}}
    with pytest.raises(ValueError, match="Expected service"):
        daily_ledger([Load(a, c, "A", 1)])


def test_source_variation_and_public_results():
    check()
    data = json.loads((HERE / "calendar-flow.json").read_bytes())
    lock = json.loads((HERE / "calendar-lock.json").read_bytes())
    for name in ("main", "other"):
        c = data[name]
        t, u, v = map(F, c["zero_drift_threshold_national_routes_US"])
        assert 0 < u < F(3, 100) < v < t
        assert F(c["spread_at_5"]) > F(3, 4)
    with pytest.raises(ValueError, match="Lock"):
        confirm(data, dict(lock, sha256="b" * 64))
    data["inspections"]["series"]["all"]["total"][1][0] += 1
    with pytest.raises(ValueError, match="Year totals"):
        confirm(data, lock)


def test_simultaneous_counterexample_and_one_date_bound():
    data = json.loads((HERE / "calendar-flow.json").read_bytes())
    a, b = data["prior"], data["current"]
    # All six cells use the same drift. No aggregation of independently optimized headlines.
    for d in (F(2, 100), F(3, 100), F(5, 100)):
        signs = []
        for u, v in ((1, 0), (F(79, 100), 0), (1, F(14, 100)), (F(1, 2), F(1, 2))):
            slots = [(d, 0), (1, 1 - d), (1, 1 - d), (u, u), (v + d, v), (d, 0)]
            deltas = [b[1][i] - a[1][i] for i in range(3)]
            for j, (x, y) in enumerate(slots):
                m, i = 2 * (j // 3), j % 3
                assert 0 <= x <= 1 and 0 <= y <= 1 and abs(x - y) <= d
                deltas[i] += b[m][i] * y - a[m][i] * x
            assert deltas[0] < 0
            signs.append(sum(deltas) < 0)
            if d == F(5, 100):
                assert sum(deltas) == -F(701018009, 2) + 1711510000 * (1 - u) + 2514330000 * v
        assert signs == [d > F(2, 100), False, False, False]
