"""Challenge geography coverage and the stock feasibility calculation independently."""

import json
from fractions import Fraction
from itertools import product

import pytest
from steel_balance import PUBLIC
from steel_balance_buffer import change, comparison, flexible_floor, missed_run, reserves, summary
from steel_balance_census import CN, CONS, GEN, WORLD
from steel_balance_routes import AIR, BOX, VESSEL, decode


def possible(e, d, o, k):
    """All integer allocations of arrivals and carry. Never borrow forward."""
    stocks = {o}
    for supply, use in zip(e, d, strict=True):
        stocks = {
            saved
            for x in stocks
            for bought in range(supply + 1)
            for saved in range(min(k, x + bought - use) + 1)
        }
    return bool(stocks)


def test_every_three_month_path_against_reachable_inventories():
    trials = 0
    for path in product(range(3), repeat=6):
        e, d = path[:3], path[3:]
        opening, bound, _, _ = reserves(e, d)
        for cap in range(7):
            for o in range(cap + 1):
                assert possible(e, d, o, cap) == (o >= opening and cap >= bound)
                trials += 1
    assert trials == 20412


def test_a_large_final_receipt_cannot_fill_an_earlier_order():
    d = [2, 2, 2, 2]
    assert reserves([9, 0, 0, 0], d) == (0, 6, 1, 4)
    assert reserves([0, 0, 0, 9], d) == (6, 6, 0, 3)
    a = summary([1, 2, 3], [0, 4, 1], [Fraction(4, 3)] * 3)
    assert a == dict(opening=2, required_capacity=2, binding_months=[1, 1], no_carry_gap=2)
    assert missed_run([0, 0, 2, 0, 0]) == (0, 2)
    assert missed_run([1, 1, 2]) == (0, 0)
    for e, f in (([], []), ([1], []), ([-1], [2]), ([1], [-1])):
        with pytest.raises(ValueError):
            reserves(e, f)


def test_use_band_bound_and_proportional_reductions():
    for n in range(1, 7):
        allocations = [v for v in product((1, 2, 3), repeat=n) if sum(v) == 2 * n]
        for k in range(1, n + 1):
            low = min(sum(v[:k]) for v in allocations)
            assert flexible_floor(n, k, 2 * n, Fraction(1, 2)) == low
    assert flexible_floor(12, 7, 25_000_000, Fraction(1, 2)) == 9_375_000
    assert flexible_floor(12, 7, 25_000_000, 0) == Fraction(175_000_000, 12)
    with pytest.raises(ValueError):
        flexible_floor(12, 13, 25_000_000, 1)


def test_remove_only_this_years_chinese_volume():
    w = [100] * 12 + [110] * 12
    c = [60] * 12 + [15] * 12
    out = comparison(range(12), w, c)
    assert out["other"] == 660 and out["all"] == 120
    assert out["if_no_China_annual_change"] == -60
    assert out["if_prior_months_no_China"]["opening"] == 60
    assert out["if_ten_pct_less_no_China"]["required_capacity"] == 0
    with pytest.raises(ValueError):
        change([1, 1], [2, 0])


def fake(port=False):
    rows = []
    for country in (CN, WORLD):
        row = {"time_id": "January 2024", "countries_label": country}
        if port:
            row.update(
                port_label="Town",
                commodities_label="721012 tin",
                **{VESSEL: "8", BOX: "3", AIR: "0"},
            )
        else:
            row.update(
                district_label="Town",
                commodities_label="7210120000 tin (kg)",
                cty_subco_label="All Country Subcodes",
                rate_prov_label="All Rate Provisions",
                **{CONS: "7", GEN: "8"},
            )
        rows.append(row)
    return dict(
        data=rows, totalNodes=2, totalPages=1, totalRows=1, message=None, totalVerticalPages=0
    )


def read(doc, port=False):
    return decode(doc, {"1": WORLD, "2": CN}, {"3": "Town"}, [202401], port)


def test_world_totals_duplicates_filters_units_and_blank_data():
    entries, n = read(fake())
    assert n == 2 and entries[202401, "3", CN, CONS] == 7
    for k, v in (
        (GEN, "0"),
        (CONS, ""),
        (CONS, "***"),
        ("district_label", "Other"),
        ("commodities_label", "7210120000 tin (no)"),
        ("countries_label", WORLD),
        ("rate_prov_label", "One provision"),
    ):
        doc = fake()
        doc["data"][0][k] = v
        with pytest.raises(ValueError):
            read(doc)
    truncated = fake()
    truncated["totalPages"] = 2
    with pytest.raises(ValueError):
        read(truncated)


def test_do_not_add_container_weight_twice():
    goods, n = read(fake(True), True)
    assert goods[202401, "3", CN, VESSEL] == 8 and n == 3
    invalid = fake(True)
    for row in invalid["data"]:
        row[BOX] = "9"
    with pytest.raises(ValueError):
        read(invalid, True)


def results():
    return json.loads(PUBLIC.read_bytes())["silgan_kg"]["routes"]


def test_sign_disagreement_must_survive():
    r = results()
    assert r["longest_China_gap"] == [202505, 202511] and r["months"] == [202503, 202602]
    assert r["previous"]["China"]["earlier_months"] == 7
    cross = r["comparison"]
    assert cross["three"]["gap_yoy"]["all"] == -5_396_686
    assert cross["three"]["gap_yoy"]["other"] == 17_345_480
    assert cross["three_general"]["gap_yoy"]["all"] < 0
    for key in ("without_New_Orleans", "US", "five_gross_vessel"):
        assert cross[key]["gap_yoy"]["all"] > 0
    assert r["geography"]["five_gross_vessel"]["China"]["gap"] == 0
    assert r["geography"]["three"]["China"]["gap"] == 0
    assert r["geography"]["US"]["China"]["gap"] > 0
    assert r["geography"]["three"]["France_Spain"]["peak_rolling_year"] == 180438


def test_capacity_is_distinct_from_initial_stock_and_from_an_annual_gap():
    r = results()
    three = r["uniform"]["three"]
    c = three["China"]
    assert c["annual"] == 29_240_060 and c["months_with_entries"] == 3
    assert c["opening"] == 14_581_885 and c["required_capacity"] == 14_583_334
    assert c["binding_months"] == r["longest_China_gap"]
    assert three["world"]["no_carry_gap"] == 0 and three["Taiwan"]["opening"] == 0
    k = r["alternative_timing"]["China"]
    assert k["windows"] == k["enough_annual"] == 13 and k["enough_with_zero_opening"] == 2
    h = r["comparison"]["three"]["year_yoy"]
    assert h["if_prior_months"]["required_capacity"] == 18_828_452
    assert h["if_prior_months_no_China"]["opening"] == 5_676_014
    assert h["if_ten_pct_less_no_China"]["opening"] == 0
