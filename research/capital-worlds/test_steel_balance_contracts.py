"""Distinguish absent offers, ceilings, award discrepancies and annual purchases."""

import json
from fractions import Fraction

import pytest
import steel_balance_contracts as c
from steel_balance import PUBLIC


def test_weight_conversion_requires_independent_agreement():
    cases = {"a": 2, "b": 4}
    # Each row has an independent max and award, in pounds.
    caps = {"a": (6, 3), "b": (6, 6)}
    assert c.weight_limits(cases, caps) == (1.5, 2)
    with pytest.raises(ValueError, match="Inconsistent"):
        c.weight_limits(cases, {**caps, "a": (6, 4)})
    with pytest.raises(ValueError, match="Unmatched"):
        c.weight_limits(cases, {"b": (9, 6)})
    with pytest.raises(ValueError, match="capacity"):
        c.weight_limits(cases, {**caps, "a": (2, 3)})
    with pytest.raises(ValueError, match="slack"):
        c.weight_limits(cases, {**caps, "a": (4, 3)})


def test_empty_offer_distinct_from_zero_award_or_partial_award():
    def row(label, cell):
        return "VEGETABLE, CANNED " + label + " CS 12.000 Vendor Name " + cell

    empty = row("PEAS", "Offer Price Quantity Awarded ")
    zero = row("BEANS", "Offer Price $1.0000 Quantity Awarded 0.000 ")
    partial = row("VEG MIX", "Offer Price $2.0000 Quantity Awarded 8.000 ")
    items = list(c.allocations(empty + zero + partial))
    assert [item[:3] for item in items] == [
        ("100314", 12, []),
        ("100306", 12, [0]),
        (c.MIX, 12, [8]),
    ]
    for bad in [
        zero.replace("0.000 ", ""),
        partial.replace("8.000 ", "13.000 "),
        empty.replace("Vendor", ""),
    ]:
        with pytest.raises(ValueError):
            list(c.allocations(bad))


def test_missing_vendor_remains_missing_and_duplicates_fail():
    header = (
        "Vendor #",
        "Vendor Name",
        "Group",
        "Category",
        "Material #",
        "Material Description",
        "Quantity",
        "Unused",
    )
    a = ("1", c.SENECA, "", "VEGETABLE, CANNED", c.CORN, "CORN", 3, None)
    b = ("2", "B", "", "VEGETABLE, CANNED", c.MIX, "MIX", 4, None)
    products = {c.MIX: "MIX", c.CORN: "CORN"}
    total, seneca, n = c.measured(iter([header, a, b]), products)
    assert total == {c.CORN: 3, c.MIX: 4} and seneca.get(c.MIX) is None and n == 2
    for items in ([a, b, b], [b], [a, b[:-2] + (Fraction(3, 4), None)]):
        with pytest.raises(ValueError):
            c.measured(iter([header, *items]), products)


def test_distinct_procurement_boundaries_and_bid_inconsistencies():
    r = json.loads(PUBLIC.read_bytes())["usda_master_rounds"]
    j = r["june_2021"]
    assert j["cases_with_no_bid"] == {"100314": 302940}
    assert j["lines_and_offers"]["100314"] == [242, 0]
    assert j["summary_minus_array"] == {c.CORN: 180}
    assert j["partial_lines"] == 2
    later = r["july_2024"]
    assert later["lines_and_offers"][c.MIX] == [153, 459]
    assert later["summary_minus_array"] == {"100351": 330}
    levels = later["mixed_capacity"]
    assert levels["gap_fixed_to_flexible"] == [42120, 37260]
    assert levels["extra_cases_if_flexible"] == 4860
    assert levels["limits"] == 20 and levels["at_limit"] == 18
    data = r["asked_and_awarded_2021_then_2024_in_cases"]
    assert data["111053"] == [25080, 25080, 96360, 96360]
    x, y, u, v = data["matched_24_300"]
    assert (x - y, u - v) == (1039860, 42120)
    annual = r["annual_purchases"]
    assert sum(row["selected_vendor_items"] for row in annual.values()) == 103
    assert annual["2022"]["whole_corn_peas_mix_lb"][1] == 2187000
    assert annual["2025"]["seneca_listed_lb_same_order"][0] is None
    assert annual["2025"]["matched_24_300_lb"] < annual["2024"]["matched_24_300_lb"]
    assert annual["2025"]["frozen_corn_lb"] > annual["2024"]["frozen_corn_lb"]
