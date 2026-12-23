import json

import pytest
from physical import HERE, goods, observed, split


def test_do_not_accept_estimated_weights_or_counts():
    r = dict(qtyUnitCode=5, qty=12, isQtyEstimated=False, netWgt=15, isNetWgtEstimated=True)
    assert observed(r) == 12 and observed(r, True) is None
    for patch in (dict(qtyUnitCode=-1), dict(qty=0), dict(qty=11.1), dict(isQtyEstimated=True)):
        assert observed(r | patch) is None


def test_no_empty_or_unreconciled_flows():
    with pytest.raises(ValueError):
        goods([], 2024, ["84"])
    with pytest.raises(ValueError):
        split(12, 8, 5)


def test_published_counts():
    data = json.loads((HERE / "physical.json").read_text())
    rows = data["item_counts_cn_x_us_x_dx_rx_rx_pct"]
    paired = []
    for series in rows.values():
        assert len(series) == 5
        for cn, x, dx, rx, pct in series.values():
            assert split(x, dx, rx) == [x, dx, rx, pct]
            if cn is not None:
                paired.append(cn > x)
    assert len(rows) == 9 and len(paired) == 21 and all(paired)
    assert data["paired_reported_weights"] == []
    a, b = rows["842952"]["2020"], rows["842952"]["2024"]
    assert [b[i] - a[i] for i in (1, 2, 3)] == [4152, 486, 3666]
    assert len(data["production_tonnes_2024"]) == 5
