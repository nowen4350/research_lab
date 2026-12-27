"""Check the supplier evidence before using it in an origin graph."""

import pytest
from honghai import SOURCE, reconcile, verify

from data.evidence import read


def test_group_and_company_are_different_scopes():
    entry = read(SOURCE)
    assert verify(entry) == dict(
        sheet=40362,
        heat_exchanger=52011,
        plastic=90792,
        midea_group=183165,
        all_customers=216411,
        group_basis_points=8464,
    )
    entry["new_order_reserve"]["unit"] = "machines"
    with pytest.raises(ValueError, match="scale"):
        verify(entry)


def test_dropped_and_reassigned_entries():
    entry = read(SOURCE)
    rows = entry["new_order_reserve"]["rows"]
    with pytest.raises(ValueError):
        reconcile(rows[:-1])
    rows[0], rows[6] = rows[6], rows[0]
    with pytest.raises(ValueError):
        verify(entry)


def test_graph_locations():
    entry = read(SOURCE)
    entry["links"][0]["pages"] = [999]
    with pytest.raises(ValueError, match="page"):
        verify(entry)
