"""Counterfactual boundaries against enumeration and calendar arithmetic."""

from datetime import date, timedelta
from itertools import combinations
from random import Random
from types import SimpleNamespace

import pytest
from objection_csi import compatible_range, early_service, reach
from objection_geometry import INCH, Profile, allowances, menu
from objection_portal import Entry, interval, rolling, totals


def test_subtotals_against_complete_baskets():
    rng = Random(2004)
    for _ in range(120):
        qty = [rng.randrange(1, 12) for i in range(10)]
        k = rng.randrange(1, 7)
        target = rng.randrange(3, 35)
        split = rng.randrange(0, 11)
        possible = [
            (sum(i < split for i in c), sum(qty[i] for i in c if i < split))
            for c in combinations(range(10), k)
            if sum(qty[i] for i in c) == target
        ]
        actual = compatible_range(qty[:split], qty[split:], k, target)
        if not possible:
            assert actual is None
        else:
            c, q = zip(*possible, strict=True)
            assert actual == {
                "distinct_totals": len(set(q)),
                "kt_range": [min(q), max(q)],
                "count_range": [min(c), max(c)],
            }
    with pytest.raises(ValueError):
        reach([3, -1], 2, 7)


def test_calendar_cap_includes_partial_months():
    case = early_service(56)
    assert case["last"] == "2018-08-30"
    assert case["months"] == 3 and case["available_at_most_t"] == 42000
    assert not case["first_equal_parcel_exceeds_ceiling"]
    assert early_service(56, 9000)["first_equal_parcel_exceeds_ceiling"]
    assert early_service(80)["months"] == 4
    with pytest.raises(ValueError, match="expansion"):
        early_service(90)


def test_gauge_screen_and_incomplete_evidence():
    text = (
        'CAST INTO SLAB FORM AT 8.00", 8.75" AND 9.11" THICKNESSES, '
        'AT WIDTHS THROUGH 106", AND VARIABLE LENGTHS THROUGH 480".'
    )
    p = menu(SimpleNamespace(capability_note=text))
    assert p == Profile((8, 8.75, 9.11), 106, 480)
    assert abs(8.75 * INCH - 222.25) < 1e-8
    r = SimpleNamespace(
        dimension_note="THICKNESS PLUS 7 MM, MINUS 7 MM. WIDTH PLUS 15 MM, MINUS 15 MM."
    )
    assert allowances(r) == (7, 15)
    risk, fit = p.screen(((215, 215), (100, 150), (105, 120)), 7)
    assert fit and min(risk.values()) == 0.25
    assert min(p.screen(((215, 215), (100, 150), (105, 120)), 7.25)[0].values()) == 0
    assert not p.screen(((222, 222), (100, 150), (105, 3000)), 7)[1]
    assert p.screen(((222, 222), (100, None), (105, 3000)), 7)[1] is None
    with pytest.raises(ValueError):
        p.screen(((None, 2), (1, 1), (1, 1)))
    with pytest.raises(ValueError):
        allowances(SimpleNamespace(dimension_note="no tolerance"))
    with pytest.raises(ValueError):
        menu(SimpleNamespace(capability_note="unproved"))


def test_annual_volume_extremes_match_naive_calendar():
    def episode(d, ts, qty):
        r = SimpleNamespace(day=d, tonnes=qty)
        return Entry(r, ("one", "one", "two"), ts, "", "")

    a, b = date(2020, 1, 12), date(2020, 11, 2)
    rows = [
        episode(date(2019, 6, 13), (date(2019, 7, 21),), 14),
        episode(date(2019, 12, 5), (a, b), 52),
        episode(date(2020, 8, 1), (date(2020, 12, 1),), 42),
        episode(date(2020, 12, 31), (date(2021, 1, 10),), 9),
    ]
    out = totals(rows)
    assert out["once_t"] == 117 and out["distinct_t"] == 234 and out["marks_t"] == 351
    z = rolling(rows)
    series = [[], [], []]
    for j in range(203):
        end = date(2020, 6, 13) + timedelta(days=j)
        start = end.replace(year=end.year - 1)
        for i in range(3):
            actual = sum(x.r.tonnes for x in rows if interval(x, start, end)[i])
            series[i].append(actual)
    for k, v in zip(("received", "must", "may"), series, strict=True):
        assert z[k]["minimum"][0] == min(v)
        assert z[k]["maximum"][0] == max(v)
        assert z[k]["n"] == len(v)
