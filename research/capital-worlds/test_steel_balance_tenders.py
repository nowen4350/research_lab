"""A bid line can split across trucks, and two bid numbers can mean the same need."""

import json
from collections import Counter
from itertools import permutations

import pytest
import steel_balance_tenders as tender
from steel_balance import PUBLIC
from steel_balance_tenders import Lot

OCT = "10/01/2022-10/15/2022"
NOV = "11/01/2022-11/15/2022"


def test_split_item_number_and_trucks_are_accounted_once():
    schedule = f"""Bid invitation Item details
    1234 100314 PEAS CAN-24/300 {OCT}    00001 CS
    0                  14.000
    9990 100314 PEAS CAN-24/300 {NOV}    00002 CS
                       17.000
    Total Quantity for PEAS CAN-24/300    CS
                       31.000
    Total Quantity for Invitation       CS
                       31.00
    0"""
    orders = tender.requested(schedule)
    assert orders[12340] == Lot("100314", OCT, "00001", 14)
    assert orders[9990] == Lot("100314", NOV, "00002", 17)
    doc = """17 cases of 100314 - PEAS
    TOTAL 14.000 CS
    PURCHASE DETAILS
    12340 CITY 8.000CS
    12340 CITY 6.000CS
    Contractor Total 14.000 CS"""
    ids, packer, facts = tender.awards(doc, orders)
    assert ids == {12340} and not packer
    assert (facts["award_lines"], facts["awarded_items"]) == (2, 1)
    for old, new in [("17 cases", "18 cases"), ("12340", "9990"), ("6.000", "5.000")]:
        with pytest.raises(ValueError):
            tender.awards(doc.replace(old, new), orders)
    for old, new in [("17.000", "18.000"), ("24/300", "6/10"), ("00002 CS", "2 CS")]:
        with pytest.raises(ValueError):
            tender.requested(schedule.replace(old, new))


def test_same_cases_and_item_in_another_window_or_material_are_not_coverage():
    a = Lot("100311", OCT, "00001", 5)
    moved = a._replace(zip_code="00002")
    r = tender.match([a], [moved], [moved])
    assert r["uncovered_if_linked"] == [0, 5]
    for other in (a._replace(material="100314"), a._replace(period=NOV), a._replace(cases=4)):
        with pytest.raises(ValueError, match="Different request"):
            tender.match([a], [other], [other])
    with pytest.raises(ValueError, match="outside"):
        tender.match([a], [a], [a, a])


def test_exact_match_counts_multiplicity_against_all_assignments():
    x = Lot("100314", NOV, "00003", 10)
    y = x._replace(zip_code="00004")
    z = x._replace(zip_code="00005")
    prior = [x, x, y, z]
    for new in ([x, y, z, z], [y, y, z, y], [x, y, x, x]):
        for n in range(len(new) + 1):
            winners = new[:n]
            actual = tender.match(prior, new, winners)
            possible = max(
                sum(a.cases for a, b in zip(order, winners, strict=False) if a == b)
                for order in permutations(prior)
            )
            assert actual["covered_exact"] == possible
            assert actual["covered_if_zip_can_change"] == 10 * n


def test_2022_awards_and_reported_reasons_reconcile():
    r = json.loads(PUBLIC.read_bytes())["usda_definite_delivery_2022"]
    cases = r["asked_may_awarded_may_awarded_june_remaining_with_zip_changes"]
    assert cases["all_24_300"] == [1132470, 618750, 236970, 276750]
    assert cases["all_6_10"] == [406752, 318288, 0, 88464]
    q = r["matching"]
    assert sum(q["exact_recovery_by_month"]) == q["covered_exact"] == 236271
    assert sum(q["prior_short_cases_by_month"]) == q["later_cases"] == 513720
    assert (q["exact_lots"], q["later_lots"]) == (386, 388)
    assert q["uncovered_cans_if_linked"] == [6642000, 6658776]
    assert r["unawarded_in_june_by_reason"] == {"no offers": 215460, "vendor constraints": 61290}
    assert r["seneca_awarded_cases"] == [0, 112140]
    assert Counter(r["seneca_second_by_material"]) == {"100320": 63180, "100311": 48960}
    assert r["may"]["award_lines"] > r["may"]["awarded_items"]
    assert cases["100314"][0] == cases["100314"][3]
    assert 0 < cases["100311"][1] < cases["100311"][2]
    assert cases["100310"][1] + cases["100310"][2] == cases["100310"][0]
