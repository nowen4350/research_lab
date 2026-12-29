"""Independent measures must retain vintages, crop, unit and market distinctions."""

import json
from fractions import Fraction

import pytest
import steel_balance_harvest as crop
from steel_balance import PUBLIC

R = json.loads(PUBLIC.read_bytes())["crop_check_short_tons_except_acres"]


def test_processing_does_not_equal_canning():
    early = R["2014_2015"]
    a, b = early["canning"], early["freezing"]

    def change(row):
        return row[1] - row[0]

    assert (a["crops_down"], b["crops_down"]) == (2, 4)
    assert change(a["sweet_corn"]) == -139960
    assert change(b["sweet_corn"]) == 60250
    assert change(a["six_crops"]) == -34465
    assert change(a["six_crops"]) - change(a["sweet_corn"]) == 105495
    assert change(b["six_crops"]) == 70620
    assert change(a["sweet_corn_acres_harvested"]) < 0 < change(b["sweet_corn_acres_harvested"])


def test_missing_separate_from_zero_and_from_price_column():
    test_rows = [
        ["347", "u", "", "(tons)", "(tons)", "(tons)"],
        ["347", "d", "Canning 1/", "-", "1031640", "(NA)"],
        ["347", "u", "", "(dollars)", "(dollars)", "(dollars)"],
        ["347", "d", "Canning 1/", "113.00", "103.00", "91.80"],
    ]
    q = crop.column(test_rows, "Canning", "(tons)")
    assert q == [0, 1031640, None]
    with pytest.raises(ValueError, match="Missing"):
        crop.integers(q)
    with pytest.raises(ValueError, match="fractional"):
        crop.integers(iter([Fraction(3, 2)]))
    with pytest.raises(ValueError, match="Nonunique"):
        crop.column(test_rows * 2, "Canning", "(tons)")
    with pytest.raises(ValueError, match="Nonunique"):
        crop.column(test_rows, "Canning", "(1,000 cwt)")


def test_another_same_unit_column_is_not_production():
    titles = ["Yield per acre"] * 3 + ["Total production"] * 3
    rows = [
        ["315", "h", "", *titles],
        ["315", "u", "", *(["(cwt)"] * 3), *(["(1,000 cwt)"] * 3)],
        ["315", "d", "state", "1", "1", "1", "2", "3", "4"],
        ["315", "h", "", "Harvested not sold"],
        ["315", "u", "", *(["(1,000 cwt)"] * 6)],
        ["315", "d", "state", "0", "0", "0", "0", "0", "0"],
    ]
    with pytest.raises(ValueError, match="Nonunique"):
        crop.column(rows, "state", "(1,000 cwt)", 3)
    assert crop.column(crop.yield_section(rows), "state", "(1,000 cwt)", 3) == [2, 3, 4]


def test_2018_wisconsin_comparison_and_missing_processing():
    pair = R["2017_2018"]
    corn, peas = pair["Sweet Corn"], pair["Green Pea"]
    assert peas["Minnesota"]["processing"] is None
    assert corn["Minnesota"]["processing"] == [889934, 744006]
    for crop_type in (corn, peas):
        state = crop_type["Minnesota"]
        assert state["change_from_yield"] < state["change_from_area"] < 0
        p, q = crop_type["Wisconsin"]["processing"]
        u, v = crop_type["United States"]["processing"]
        assert p < q and u > v


def test_vintages_reverse_fresh_market_but_not_processing():
    series = R["sweet_corn_by_feb_release"]
    assert set(series) == {"2023", "2024", "2025", "2026"}
    for report, data in series.items():
        assert data["first_crop"] == int(report) - 3
        assert max(map(abs, data["us_utilized_minus_both"])) <= 12
    a, b = series["2025"], series["2026"]
    assert a["us_processing"][-1] < a["us_processing"][-2]
    assert b["us_processing"][1] < b["us_processing"][0]
    assert b["us_processing"][1] - a["us_processing"][-1] == 38701
    assert a["us_fresh"][-1] < a["us_fresh"][-2]
    assert b["us_fresh"][1] > b["us_fresh"][0]


def test_region_production_change_is_land_plus_yield():
    case = R["sweet_corn_by_feb_release"]["2026"]
    a, b, c = case["mn_wi_production_all"]
    land = case["mn_wi_change_from_area_at_prior_yield"]
    crop_yield = case["mn_wi_change_from_yield_at_current_area"]
    assert land == [-123850, 84675]
    assert crop_yield == [-200250, 0]
    assert [acres + y for acres, y in zip(land, crop_yield, strict=True)] == [b - a, c - b]
