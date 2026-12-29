"""Checks on public aggregates and sharp conditional inventory bounds."""

import json
from fractions import Fraction as F
from itertools import product

import pytest
from steel_balance import PUBLIC
from steel_balance_cans import scaled
from steel_balance_history import reported
from steel_balance_mix import deficits, least_peak, mix_interval, stocks

R = json.loads(PUBLIC.read_text())["earlier_and_stress"]


def test_2015_and_comparison_periods():
    a = R["earlier_short_tons"]
    diff = a["changes"]["2015"]
    assert diff["imports_china"] == -15044
    assert diff["imports_other"] == 91425
    assert diff["us_shipments"] == -239076
    assert diff["imports"] + diff["us_shipments"] == -162695
    assert a["periods"]["2014"]["mill_build"] is None
    assert a["periods"]["2015"]["mill_build"] == -63037
    assert a["periods"]["2015"]["exports_and_other"] == 720
    assert a["periods"]["2016M1-9"]["exports_and_other"] == 730
    assert a["periods"]["2017M1-9"]["exports_and_other"] == 3508
    assert a["two_year_constant_requirement"] == 369631
    assert all(
        d["imports_china"] > 0 > d["apparent"] for k, d in a["changes"].items() if k != "2015"
    )


def test_producer_and_customs_boundaries():
    a = R["earlier_short_tons"]["periods"]
    shortfall = []
    for y in a.values():
        assert y["sales_minus_us_shipments"] == y["net_sales"] - y["us_shipments"]
        if y["mill_build"] is not None:
            shortfall.append(y["production"] - y["mill_build"] - y["net_sales"])
    assert shortfall == [0, 0, 0, -1]
    b = R["annual_trade_stress"]
    first, last = b["world_2014_2015_kg"]
    assert first["exports"] > last["exports"] > last["reexports"] > first["reexports"]
    assert b["us_shipments_plus_imports_minus_reexports_st"] == -170909
    assert b["net_sales_plus_imports_minus_exports_st"] == -136321
    assert b["plate_aisi_plus_net_trade_kg"] == -83591431
    assert b["if_incomplete_base_total_used_kg"] - b["plate_aisi_plus_net_trade_kg"] == 80_000_000


def test_ten_month_reversal_and_japan_dependence():
    h = R["paired_detail"]
    c = R["annual_comtrade_kg_2014_2015"]
    assert list(h["excluded_yymm"].keys()) == ["1509", "1510", "1611", "1703"]
    assert [z["paired_months"] for z in h["paired_kg"].values()] == [10, 9, 8]
    assert h["paired_kg"]["15"]["china"] > 0 > c["china_change"]
    loss, lo, hi = c["tin_china_rest_ex_japan_range"]
    assert 0 < -loss < lo < hi
    assert c["chromium_china_rest_rest_ex_japan"] == [-2412171, -6193408, 6863273]
    by_group = c["coatings"]
    assert by_group["covered_without_japan"] == [by_group["loss"]] * 2
    assert by_group["covered_with_japan"] < by_group["loss"]
    assert c["hs6"]["covered_without_japan"][1] < c["hs6"]["loss"]


def test_reject_incomplete_preview(tmp_path):
    f = tmp_path / "short.json"
    f.write_text('{"count": 11, "data": []}')
    with pytest.raises(ValueError, match="missing subheading"):
        reported(f, 2014)


def test_epa_vintages_reverse_the_apparent_mass_trend():
    check = R["mix_sensitivity_short_tons"]["epa_scale_stress"]
    old, new = check["as_first_printed"], check["revised_base"]
    assert old["generation_change_pct"] > 0 > new["generation_change_pct"]
    assert old["required_opening_st"] == 544916
    assert new["required_opening_if_nearest_10000_st"][0] == 0
    assert 10016 < new["required_opening_st"] < 10017
    assert (
        check["min_loading_cut_pct_if_same_cans"] > check["min_cut_pct_with_favorable_rounding"] > 2
    )
    assert -new["generation_change_pct"] > check["fastest_cmi_drop_pct"]


def test_simultaneous_rounding_extrema_and_no_borrowing_from_year_two():
    supply = [200, 152, 260]
    assert scaled(supply, [20, 17, 21]) == (18, 18)
    vals = [
        scaled(supply, [i, j, k])[1]
        for i, j, k in product((19, 20, 21), (16, 17, 18), (20, 21, 22))
    ]
    assert min(vals) == scaled(supply, [20, 17, 21], 1)[1]
    assert max(vals) == scaled(supply, [20, 17, 21], -1)[1]
    with pytest.raises(ValueError):
        scaled(supply, [0, 5, 12])


def test_generated_exact_peak_and_witness():
    # Integer endpoints make each two-point optimum either pure or a rational
    # with denominator at most 8. Brute force all attainable candidate shares.
    shares = {F(i, j) for j in range(1, 9) for i in range(j + 1)}
    for a, b, c, d in product(map(F, range(-2, 3)), repeat=4):
        pts = {"one": (a, b), "two": (c, d)}
        value, weights, _ = least_peak(pts)
        assert sum(weights.values()) == 1 and min(weights.values()) >= 0

        def peak(w, a=a, b=b, c=c, d=d):
            return max(0, a * w + c * (1 - w), b * w + d * (1 - w))

        assert peak(weights.get("one", 0)) == value == min(map(peak, shares))


def test_three_categories_and_fixed_other():
    # Equal total flows cannot cover an early shortage with future arrivals.
    z = stocks([100, 80, 120], {"steady": [1, 1, 1]})
    assert z["maximum_required_opening"] == 20
    assert z["minimum_opening"] == 20 and z["uniform_requirement_cut_pct_to_avoid_opening"] == 20
    z = stocks([100, 120, 80], {"steady": [1, 1, 1]})
    assert z["minimum_opening"] == 0 and z["min_year_one_stock_if_zero_opening"] == 20
    assert deficits([100, 120, 80], {"steady": [1, 1, 1]})["steady"] == (-20, 0)
    with pytest.raises(ValueError):
        deficits([1, 2, 3], {"fixed_other": [1, 1, 1]})
    with pytest.raises(ValueError):
        mix_interval(1, 1, {"a": (0, 1)})


def test_observed_peak_relaxations_and_missing_uses():
    h = R["mix_sensitivity_short_tons"]
    a, b = (h["two_year_paths"][k]["fine"] for k in ("2014", "2021"))
    assert a["minimum_opening"] == pytest.approx(107342.539318, abs=1e-6)
    assert 0 < a["minimum_opening_optimistic_rounding"] < a["minimum_opening"]
    assert a["min_year_one_stock_if_zero_opening"] is None
    assert b["minimum_opening"] == 0
    assert b["min_second_gap_if_first_balances"] > 145811
    assert 84877 < b["min_year_one_stock_if_zero_opening"] < 84878
    assert h["2015"]["mix"]["low"] > 0 > h["2016"]["mix"]["low"]
    assert h["2022"]["food_signed_gap"] < 0 < h["2023"]["food_signed_gap"]
    assert h["2023"]["mix"]["low"] < 0
    for scenario in h["two_year_paths"].values():
        assert scenario["fine"]["minimum_opening"] <= scenario["coarse"]["minimum_opening"]
