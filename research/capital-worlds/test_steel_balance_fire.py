"""Independent enumeration of small integer transport plans and real aggregate checks."""

import json
from itertools import product

import pytest
from steel_balance import PUBLIC
from steel_balance_fire import (
    TIN,
    US,
    broad_rows,
    kg,
    read_part,
    reconcile,
    selection,
    transit,
    unmatched,
    unmatched_both,
)


def enumerate_plans(x, y, low, high):
    """Assign distinct kg, including unobserved suppliers at both boundaries."""
    n = len(x)
    buyers = [t for t, count in enumerate(y[: n + high]) for _ in range(count)]
    choices = [
        (None, *range(t + low, t + high + 1)) for t, count in enumerate(x) for _ in range(count)
    ]
    feasible = set()
    best = None
    for targets in product(*choices):
        left = buyers.copy()
        for j in targets:
            if j is None:
                continue
            if j not in left:
                break
            left.remove(j)
        else:
            lost_x = targets.count(None)
            lost_y = sum(high <= t < n + low for t in left)
            if best is None or lost_x + lost_y < sum(best):
                best = (lost_x, lost_y)
            if lost_x + lost_y == 0:
                feasible.add(sum(t < high for t in left))
    return feasible, best


def test_two_sided_bounds_against_every_small_assignment():
    trials = 0
    for low, high in ((0, 0), (0, 1), (1, 1), (0, 2), (1, 2), (2, 2)):
        n = 3
        for x in product(range(2), repeat=n):
            for y in product(range(2), repeat=n + high):
                actual, unused = enumerate_plans(x, y, low, high)
                a, b = transit(x, y, low, high)
                assert set(range(a, b + 1)) == actual
                assert unmatched_both(x, y, low, high) == unused
                trials += 1
    assert trials == 1088


def test_both_sides_with_multi_kg_entries():
    x = [3, 0, 2, 3]
    for y in product(range(3), repeat=5):
        feasible, loss = enumerate_plans(x, y, 1, 1)
        assert unmatched_both(x, y, 1, 1) == loss
        a, b = transit(x, y, 1, 1)
        assert set(range(a, b + 1)) == feasible


def test_no_duplicate_or_future_mass():
    assert unmatched([0, 10, 0], [0, 7, 7], 1, 0, 1) == 4
    assert unmatched([0, 0, 4], [0, 3, 1], 1, 0, 1) == 3
    assert unmatched([4, 0, 0], [0, 1, 3], 1, 1, 1) == 3
    with pytest.raises(ValueError):
        unmatched([1, 1], [1, 1], 0, 0, 1)
    with pytest.raises(ValueError):
        transit([1, 1], [1, 1], 1, 2)
    with pytest.raises(ValueError):
        unmatched_both([1, 1], [1] * 4, 0, 2)


def test_only_one_side_works():
    # Perfect receipt matching over the common window need not clear every dispatch.
    assert unmatched([4, 4, 4], [0, 4, 4], 1, 1, 1) == 0
    assert unmatched_both([4, 4, 4], [0, 4, 4, 1], 1, 1) == (3, 0)
    a, b = transit([4, 4, 4], [0, 4, 4, 1], 1, 1)
    assert a > b


def test_month_scope_and_missing_kg():
    row = dict(
        typeCode="C",
        freqCode="M",
        period="202506",
        reporterCode=792,
        flowCode="X",
        partnerCode=US,
        partner2Code=0,
        motCode=0,
        cmdCode=TIN,
        customsCode="C00",
        classificationCode="H6",
        isOriginalClassification=True,
        isReported=False,
        isAggregate=True,
        isNetWgtEstimated=False,
        netWgt=3,
        qty=0,
    )

    def part(*rows):
        return read_part({"error": "", "count": len(rows), "data": rows}, 202506, "M")

    assert kg(part(row), 202506, US) == 3
    assert kg(part(row), 202506, 0) == 0
    with pytest.raises(ValueError):
        kg(part(dict(row, netWgt=None, qty=7)), 202506, US)
    with pytest.raises(ValueError):
        part(row, row)
    for change in [
        dict(partner2Code=842),
        dict(isNetWgtEstimated=True),
        dict(netWgt=1.2),
        dict(period="202505"),
        dict(reporterCode=US),
        dict(flowCode="M"),
    ]:
        with pytest.raises(ValueError):
            part(row | change)
    assert "cmdCode=721012&" in selection(202301)[1]
    assert "cmdCode=721011%2C" in selection(202501)[1]
    with pytest.raises(ValueError):
        reconcile(part(row))
    assert reconcile({**part(row), (2025, US, TIN): 3}) == 1


def test_distinct_origin_total():
    assert broad_rows(2, 3, 4, 10) == (2, 3, 4, 9, 1, 10)
    with pytest.raises(ValueError):
        broad_rows(1, 2, 1, 3)


def test_exporter_disruption_and_receipts():
    r = json.loads(PUBLIC.read_bytes())["fire_kg"]
    assert r["export_audit"]["records"] == 191
    assert r["export_audit"]["prior_2023"]["annual_minus_months"] == {"0": 39, "842": 2}
    tr = r["us_721012"]["Turkey"]
    assert tr["general"]["q2"] == tr["consumption"]["q2"] == [3883996, 10382746]
    assert r["q2_2025_general_outside_same_quarter"] == 9735025
    assert tr["consumption"]["differences_starts_april_to_september"][2] == -1595953
    assert (
        r["us_wide"]["Turkey"]["consumption"]["differences_starts_april_to_september"][2] == 1300481
    )
    u = r["table_4_10"]
    assert (
        u["numbers"] + u["dash"] == 36 * 6
        and u["short_tons"] == 156
        and u["cif_duty_thousands"] == 0
    )
    for item in r["alignment"].values():
        assert item["positive_exact_by_lag_0_to_5"] == [0, 0, 2, 0, 0, 0]
        assert item["min_unmatched_fixed_lag"][2] == 22251474
        assert item["if_all_matched_lag_one_to_four_2024_start_q2_prior_range"] == [
            10327786,
            10382746,
        ]
        joint = item["two_sided_by_first_year_and_low_delay"]
        assert joint["2024"]["1"]["opening_range_at_minimum"] == [2313, 82172]
        assert joint["2023"]["1"]["unmatched_exports_then_us_by_max_delay"]["4"] == [148, 2314]
