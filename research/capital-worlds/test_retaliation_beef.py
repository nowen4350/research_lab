"""Adverse product and supplier support checks."""

from decimal import Decimal
from types import SimpleNamespace

import pytest
from retaliation_beef import balance, within
from retaliation_beef_plan import CN, US, largest, request, series
from retaliation_exports import paired, summarize
from trade_signal_data import Route


def test_largest_includes_all_predecision_goods():
    a = SimpleNamespace(outside={3: Route(1, 8), 4: Route(1, 9), 6: Route(1, None)})
    b = SimpleNamespace(outside={3: Route(1, 3), 2: Route(1, 9)})
    index = {"a": a, "b": b}
    assert largest(index, ["a", "b"], 2) == [3, 2]
    with pytest.raises(ValueError, match="adequate"):
        largest(index, ["a", "b"], 4)
    with pytest.raises(ValueError, match="sample"):
        largest(index, ["a", "a"], 1)
    b.outside[US] = Route(1, 90)
    with pytest.raises(ValueError, match="outside"):
        largest(index, ["b"], 1)


def test_request_coverage_is_independent_of_batch_size():
    codes = ["020101", "020201", "020202", "020203"]
    suppliers = [US, 1, 2, 3, 4, 5]
    entries = list(series(codes, suppliers))
    assert len(entries) == 11 and sum(len(t) for i, f, t in entries) == 45
    assert len({(i, f, y) for i, f, t in entries for y in t}) == 45
    assert all(("partnerCode" in request(codes, i, f, t)[1]) == (i != CN) for i, f, t in entries)
    with pytest.raises(ValueError, match="periods"):
        request(codes, US, "X", [2024, 202501])
    with pytest.raises(ValueError, match="flow"):
        request(codes, US, "M", [2025])
    with pytest.raises(ValueError, match="sample"):
        list(series(codes, suppliers[:-1]))


def declarations(rows):
    world = [sum(v[i] for v in rows.values()) for i in range(2)]
    return {
        code: dict(
            netWgt=Decimal(kg),
            altQty=Decimal(kg),
            altQtyUnitAbbr="kg",
            primaryValue=Decimal(usd),
            isReported=bool(code),
            isAggregate=code == 0,
            isNetWgtEstimated=False,
            isAltQtyEstimated=False,
        )
        for code, (kg, usd) in {**rows, 0: world}.items()
    }


def test_losing_suppliers_cannot_be_ignored():
    a = declarations({US: (100, 100), 1: (30, 30), 2: (100, 40)})
    b = declarations({US: (50, 50), 1: (95, 300), 2: (50, 50), 3: (5, 5)})
    result = within(a, b, [1, 2])
    assert result["event_loss"] == 50 and not result["full"]
    assert (result["gross_up"], result["gross_down"], result["net_clipped"]) == (70, 50, 20)
    assert result["gross_clipped"] == 50 and result["continuing_clipped"] == 15
    assert result["entry"] == 5 and result["exit"] == 0
    assert result["close_clipped"] == 50  # An adverse screen can remove declining origins.
    assert result["fill_index"] == 20
    a[0]["primaryValue"] += 1
    with pytest.raises(ValueError, match="Unbalanced"):
        balance(a)
    b[1]["isNetWgtEstimated"] = True
    with pytest.raises(ValueError, match="unestimated"):
        balance(b)


def test_country_and_product_are_both_binding():
    a = {(1, "x"): (50, 200, 80, 190), (2, "x"): (20, 50, 20, 5), (1, "y"): (10, 200, 25, 300)}
    summary = summarize(a)
    assert summary["tonnes"]["possible_shift"] == 0.01 and summary["coincident"] == 0.2222222
    assert summary["reporters"] == 2 and summary["routes"] == 3
    # Aggregate net outside growth coexists with a fall on one route.
    assert summary["tonnes"]["elsewhere"] == 0.045


def test_mirror_requires_all_requested_records():
    index = {
        (US, y, "x", j): {"primaryValue": 150, "netWgt": n, "isNetWgtEstimated": True}
        for y in (202401, 202501)
        for j, n in ((0, 100), (CN, 35))
    }
    periods = ([202401], [202501])
    assert paired(index, US, "x", periods, "main") == (35, 65, 35, 65)
    assert paired(index, US, "x", periods, "unestimated") is None
    assert paired(index, US, "x", periods, "main", True) is None
    del index[US, 202501, "x", CN]
    assert paired(index, US, "x", periods, "main") is None
