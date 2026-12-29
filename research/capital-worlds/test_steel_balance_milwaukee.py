"""Port plans are not receipts. Check lot capacities and aggregates, including winter gaps."""

import json
from itertools import product

import pytest
from steel_balance import PUBLIC
from steel_balance_census import CN, CONS, GEN, WORLD, report_cells
from steel_balance_milwaukee import exposure, plan


def result():
    return json.loads(PUBLIC.read_bytes())["seneca_filings"]["port_check_kg"]


def test_port_collision_and_unknown_name():
    ports = {"A, X": "1101", "B, X": "1102", "C, Y": "3701"}
    form = {"Ports": "A, X, B, X, C, Y", "ExclusionExplanation_ShipmentQtyEstimate": "4"}
    assert plan(form, ports) == (4, {"11", "37"})
    for s in ("A, X, A, X", "B, X, C", "B, Z", ""):
        with pytest.raises(ValueError):
            plan(dict(form, Ports=s), ports)
    with pytest.raises(ValueError):
        plan(dict(form, ExclusionExplanation_ShipmentQtyEstimate="0"), ports)


def test_lots_against_all_assignments():
    n = 0
    for stock in product(range(5), repeat=3):
        cells = {(202101 + j, "37", CN, CONS): v for j, v in enumerate(stock)}
        # Exclude a different port, origin, date and flow even when they would change the result.
        cells.update(
            {
                (202101, "41", CN, CONS): 100,
                (202102, "37", WORLD, CONS): 100,
                (202105, "37", CN, CONS): 100,
                (202103, "37", CN, GEN): 100,
            }
        )
        for k in range(1, 4):
            for target in (2, 5, 6):
                r = exposure(cells, CN, 202101, 202103, {"37"}, k, target)
                choices = list(product(range(3), repeat=k))
                assert r["kg"] == sum(stock)
                assert r["top_kg"] == max(sum(stock[i] for i in set(seq)) for seq in choices)
                for pct, key in ((100, "slots_equal"), (90, "slots_equal_90pct")):
                    possible = any(
                        all(seq.count(i) * target * pct <= v * 100 * k for i, v in enumerate(stock))
                        for seq in choices
                    )
                    assert possible == (r[key] >= k)
                    n += 1
    assert n == 2250


def test_unequal_lots_policy_and_tolerance():
    cells = {(202101, "37", CN, CONS): 19, (202102, "37", CN, CONS): 1}
    r = exposure(cells, CN, 202101, 202102, {"37"}, 2, 20)
    assert r["top_kg"] == 20 and r["slots_equal"] == 1 and r["slots_equal_90pct"] == 2
    with pytest.raises(ValueError):
        exposure(cells, CN, 202102, 202101, {"37"}, 2, 20)


def test_missing_winter_only_with_explicit_sparse_local_selection():
    q = dict(
        dataset="hs_dist_i",
        time=["202101", "202104"],
        commodities=["7210120000"],
        countries=["1"],
        district=["37"],
        measures=[CONS],
    )
    row = dict(
        time_id="April 2021",
        commodities_label="7210120000 tin (kg)",
        countries_label=WORLD,
        district_label="Milwaukee, WI",
        cty_subco_label="All Country Subcodes",
        rate_prov_label="All Rate Provisions",
        **{CONS: "7"},
    )
    doc = dict(
        data=[row], totalPages=1, totalVerticalPages=0, totalNodes=1, totalRows=1, message=None
    )

    def read(**kw):
        return report_cells(doc, q, {"1": WORLD}, **kw)

    where = {"37": "Milwaukee, WI"}
    assert read(districts=where, sparse=True) == {(202104, "7210120000", WORLD, CONS, "37"): 7}
    for options in (
        {"districts": where},
        {"sparse": True},
        {"sparse": True, "districts": {"11": "Milwaukee, WI"}},
        {"sparse": True, "districts": {"37": "Chicago, IL"}},
    ):
        with pytest.raises(ValueError):
            read(**options)


def test_order_dates_and_competing_measures():
    r = result()
    c = r["checks"]
    assert c["paired_origin_or_world_months"] == 296 and c["national_2019_22"] == 96
    extra = c["six_codes_2019_22"]
    assert (
        extra["other_codes_China"] == {GEN: 0, CONS: 0} and extra["other_codes_world"] == 24_178_550
    )
    z = r["order_through_last_denial"]
    assert z["previous_and_next"] == [202007, 202407]
    assert (
        z["district_china_kg"] == z["district_general_china_kg"] == z["port_vessel_china_kg"] == 0
    )
    assert z["district_china_extended"] == z["also_chicago_china_kg"] == 0
    assert z["national_china_kg"] == 145_962_692 and z["district_turkey_kg"] == 24_307_219
    assert z["previous_china_kg"] > r["quantity_stress"]["October_China"]["requested"]
    s = r["navigation"]
    assert s["years_all_and_only_April_December"] == 7 and s["jan_2026_kg"] > 0


def test_route_and_month_choice_changes_answer():
    x = result()["quantity_stress"]
    assert x["Turkey_if_add_May"]["short_by"] == 1_078_526
    april = x["October_Turkey_to_April"]
    assert april["requested"] - april["kg"] == 742_616
    assert april["slots_equal"] == 1 and april["slots_equal_90pct"] == 2
    assert x["October_Turkey_to_July"]["slots_equal"] == 1
    jan = x["January_China"]
    assert jan["filing_to_denial"]["slots_equal"] == 1
    assert jan["full_months_before_denial"]["slots_equal"] == 0
    mar = x["March_Turkey"]["filing_to_denial"]
    assert mar["top_kg"] >= mar["requested"]
    assert mar["slots_equal"] == 1 and mar["slots_equal_90pct"] == 4


def test_national_offset_occurred_elsewhere():
    s = result()["June_2021_change"]
    assert 0 < s["same_district_overlap"] == 1_245_507
    assert s["Turkey_in_losing_districts"] + s["Milwaukee_Turkey"] == s["Turkey"]
    assert s["Milwaukee_China_both_months"] == 0 and s["China_loss_districts"] == 2
    assert s["world"] > 0 and s["Milwaukee_Turkey"] > -s["China"] > s["same_district_overlap"]
