"""Adverse product and supplier support checks."""

from types import SimpleNamespace

import pytest
from retaliation_beef_plan import CN, US, largest, request, series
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
