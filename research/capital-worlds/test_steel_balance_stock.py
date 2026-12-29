"""Downstream stock tests. Public aggregates are checked against the PDFs by 'check'."""

import json
import math
from fractions import Fraction as F
from itertools import product

import pytest
from steel_balance import PUBLIC
from steel_balance_stock import Flow, mix_threshold, paste_flows, response, totals


def test_pack_stock_and_timing():
    a = Flow(2000, 10000, 12000, 3000, 9000)
    b = Flow(3000, 8000, 11000, 1000, 10000)
    assert b.changes(a) == {"pack": -2000, "build": -3000, "disappearance": 1000, "difference": 0}
    with pytest.raises(ValueError, match="Supply"):
        Flow(3000, 8000, 8000, 1000, 7000)
    with pytest.raises(ValueError, match="Inventory"):
        Flow(3000, 8000, 11000, 1000, 11001)
    prev = (100, 80, 50, 30, 65, 30, 20, 15)
    now = (95, 90, 70, 60, 50, 40, 30, 10)
    assert paste_flows(prev, now) == ((65, 35, 20, 10), (55, 25, 10, 20))


def test_totals_keep_the_estimate_and_reporter_stock_separate():
    cover = "June 1, 2025 million tons"
    summary = (
        "June 19, 2025 U.S. Processed Tomato Supply & Movement June 2023-2024 2024-2025 "
        'All positions are stated on a "raw product tons" equivalent basis '
        "nearest 1,000 lbs. assuming 100% reporting begins June 1 and ends May 31 "
        "based on 80.0% of the industry reporting data "
        "prior reporting year) 1,000,000 2,000,000 100.0% NA "
        "Pack 3,000,000 3,000,000 0.0% NA "
        "Total Supply 4,000,000 5,000,000 25.0% NA "
        "June 1 Inventory 2,000,000 2,500,000 25.0% 2,000,000 "
        "12 Month Disappearance 2,000,000 2,500,000 25.0% NA"
    )

    def read(data):
        return totals(lambda n: cover if n == 1 else data, 202506)

    a, b, r = read(summary)
    assert a.end == b.opening == 2000000 and b.end == 2500000
    assert r == (2000000, F(4, 5))
    for bad in [
        summary + " Pack 3,000,000 3,000,000 0.0% NA",
        summary.replace("25.0% 2,000,000", "25.0% NA"),
        summary.replace("12 Month", "6 Month"),
        summary.replace("tons", "lb"),
        summary.replace("25.0% 2,000,000", "25.0% 2,600,000"),
    ]:
        with pytest.raises(ValueError):
            read(bad)


def test_coverage_bounds_against_shared_stock_by_date():
    for stocks in product(product((3, 7), (F(1, 2), F(2, 3), F(1))), repeat=3):

        def change(k, stocks=stocks):
            a, b, c = [r * (1 + q * (1 - s) / s) for (r, s), q in zip(stocks, k, strict=True)]
            return (22 + b - c) - (19 + a - b)

        rec = response(3, stocks)
        outcomes = [change(p) for p in product((0, F(1, 2), 1), repeat=3)]
        assert rec["independent_0_1"] == [math.floor(min(outcomes)), math.ceil(max(outcomes))]
        assert rec["same_k_0_1_2"] == [round(change([k] * 3)) for k in range(3)]
    with pytest.raises(ValueError):
        response(0, [(5, F(0))] * 3)


def test_size_threshold_has_equal_endpoints_and_can_be_impossible():
    for pct in range(101):
        q = mix_threshold(96, 14, pct)
        assert q * 96 + (1 - q) * 14 == F(96 * pct, 100)
    assert mix_threshold(96, 14, 10) < 0
    assert mix_threshold(96, 14, 100) == 1
    with pytest.raises(ValueError):
        mix_threshold(14, 96, 50)


def test_annual_revisions_and_bulk_negative_control():
    r = json.loads(PUBLIC.read_bytes())["processed_tomato_equivalent_tons"]
    assert r["revision_end_and_disappearance"] == {"2023": [-87000, 87000]}
    years = r["annual_changes_by_end"]
    assert len(years) == 5 and all(x["difference"] == 0 for x in years.values())
    assert years["2023"]["through_202303"]["rest_of_year"] == -518000
    assert years["2024"]["pack"] == 2251000 and years["2024"]["disappearance"] == -587000
    y = years["2025"]
    assert y["disappearance"] == 121000 and y["pack"] == -1715000
    assert y["through_202412"]["rest_of_year"] == -71000
    assert y["if_subtract_all_bulk"] == -254000 and y["if_subtract_sale_only"] == 218000
    assert y["nonresponse"]["same_k_0_1_2"] == [137000, 36185, -64630]
    assert years["2026"]["nonresponse"]["independent_0_1"][0] > 0
    assert r["woodland"]["organic_and_plum_pct"] == [[73, 55], [70, 55], [70, 55]]
