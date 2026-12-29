"""Cross-check publisher versions, time alignment, manual reading and counterexamples."""

import json
from collections import defaultdict
from datetime import datetime
from fractions import Fraction
from hashlib import sha256
from itertools import product
from types import SimpleNamespace

import pytest
import steel_balance as balance
import steel_balance_trade as trade
import steel_balance_users as users

R = json.loads(balance.PUBLIC.read_bytes())


def test_buyer_intersections_are_sharp_even_without_a_matching_table():
    # Every assignment of three binary answers to four anonymous firms.
    observed = defaultdict(set)
    for rows in product(tuple(product((0, 1), repeat=3)), repeat=4):
        observed[tuple(map(sum, zip(*rows, strict=True)))].add(sum(map(all, rows)))
    assert len(observed) == 125
    for counts, possible in observed.items():
        lo, hi = users.intersection(4, *counts)
        assert set(range(lo, hi + 1)) == possible
    for invalid in ((), (-1,), (3, 5)):
        with pytest.raises(ValueError):
            users.intersection(4, *invalid)


def test_declining_demand_and_service_shortfalls_can_coexist():
    # Membership counts differ across surveys. Use the named source for each assertion.
    early = R["buyer_count_intersections"]["review_2018_n11_all_bought_domestic_and_imported"]
    assert early["end_user_difficulty_getting_enough"] == [3, 5]
    assert early["end_user_difficulty_and_us_demand_down"] == [1, 5]
    assert early["difficulty_and_own_product_demand_down"] == [0, 5]
    assert R["buyer_count_intersections"]["final_2024_n26"]["domestic_and_china"] == [7, 12]
    review = R["buyer_count_intersections"]["review_2024_n22"]
    assert review["same_and_no_declined_acceptance"] == [4, 17]
    assert review["common_otif_raters_out_of_14"] == [6, 9]
    assert R["reported_supplier_tons"]["gap_at_conflicting_target"] == 62500
    assert R["reported_supplier_tons"]["gap_at_each_target_less_10pct"] == [55500, 60000]


def test_constraint_change_is_bounded_with_demand_down_and_no_assumed_identities():
    table = R["buyer_count_intersections"]["final_2024_n26"]
    assert table["pre_constraints_and_post_none"] == [15, 18]
    assert table["china_and_pre_constraints"] == [4, 12]
    assert table["china_and_post_no_constraints"] == [9, 12]
    assert table["china_and_pre_constraints_and_post_none"] == [1, 12]
    assert table["domestic_and_china_and_post_none"] == [4, 12]
    assert table["pre_constraints_and_post_none_and_market_down_2022_23"] == [4, 15]
    assert table["pre_constraints_and_post_none_and_end_demand_down_overall"] == [2, 13]
    assert table["can_maker_and_pre_constraints_and_post_none"] == [4, 15]
    assert table["sought_less_2023_and_post_none"] == [5, 8]


def test_rating_limits_attainable_at_every_binary_response_count():
    # All subsets of the same size are equivalent up to permutation.
    for n in range(1, 7):
        for k in range(1, n + 1):
            possible = defaultdict(set)
            for ratings in product((0, 100), repeat=n):
                possible[Fraction(sum(ratings), n)].add(Fraction(sum(ratings[:k]), k))
            for mean, values in possible.items():
                assert users.overlap_average(n, k, mean, 0) == (min(values), max(values))
    with pytest.raises(ValueError, match="overlap"):
        users.overlap_average(9, 10, 50, 0)
    results = R["otif_nonsubject_minus_domestic_pp_by_common_rater_count"]
    assert results == users.delivery_contrast()
    assert results["6"] == [-44.62, 53.48]
    assert all(lo < 0 < hi for lo, hi in list(results.values())[:-1])
    assert results["9"][0] > 0


def test_march_cutoff_without_partial_years():
    net = {i: (1000, 0) for i in trade.MONTHS}
    flags = {i: False for i in trade.MONTHS[12:]}
    for i in net:
        tag = trade.tag(i)
        if tag in ("2103", "2604"):
            net[i] = (0, 10000000)
        if tag in ("2104", "2603"):
            flags[i] = True
    years = trade.fiscal(net, flags)
    assert [d["both"] for d in years.values()] == [12] * 5
    assert [d["all_steel_offset_months"] for d in years.values()] == [1, 0, 0, 0, 1]
    net.pop(next(i for i in net if trade.tag(i) == "2412"))
    with pytest.raises(ValueError, match="Missing month"):
        trade.fiscal(net, flags)


def test_independent_issue_uses_census_volume_and_no_licenses():
    rows = [
        ("for Domestic Consumption Quantity in Metric Tons Through 6/12/2023",),
        (),
        ("Country", "6 Steel Categories", "Category", "Source Name", "Date", "Value", "Volume"),
    ]
    d = datetime(2021, 2, 1)
    china = ("China", "", "Carbon and Alloy Tin Plate")
    obs = (*china, "Census Data", d, 1234, 1.5)
    rows.extend([(*china, "License Data", d, 999, 2.5), obs])
    assert trade.sima_rows(iter(rows)) == {(d.date(), trade.PLATE): 1500}
    with pytest.raises(ValueError, match="duplicate"):
        trade.sima_rows(iter(rows + [obs]))
    with pytest.raises(ValueError, match="units"):
        trade.sima_rows(iter(rows[:-1] + [(*obs[:-1], 1.2345)]))
    audit = R["screen"]
    assert audit["sima"]["differences"] == 2
    assert audit["sima"]["china_2022_h1_kg"] == 113826309
    assert audit["d2_difference_thousandths_of_net_ton"][3:] == [11912987, 12]


def test_reject_wrong_year_mask_and_unbalanced_reading(monkeypatch):
    class Graphic(dict):
        def get_data(self):
            return self["value"]

    class Page(dict):
        def extract_text(self):
            return (
                "Primary Packaging ends by 10% 300 size cans in 2016 "
                "primary packaging used in fiscal 2025 was 15 pounds"
            )

    def image(key):
        return Graphic(
            {"/Subtype": "/Image", "value": b"image", "/SMask": Graphic(value=key.encode())}
        )

    pictures = {k: image(k) for k in ("/Im0", "/Im1")}
    page = Page({"/Resources": {"/XObject": pictures}})
    monkeypatch.setattr(users, "PdfReader", lambda _: SimpleNamespace(pages=[page]))
    fingerprints = {
        k: [sha256(b"image").hexdigest(), sha256(k.encode()).hexdigest()] for k in pictures
    }
    record = {
        "page": 1,
        "digests": fingerprints,
        "lb": [10, 1, 1, 1, 1, 1],
        "steel_pie_tenths_pct": 667,
    }
    assert users.seneca_table(None, record, "2025")["agree"]
    with pytest.raises(ValueError, match="year"):
        users.seneca_table(None, record, "2024")
    with pytest.raises(ValueError, match="foot"):
        users.seneca_table(None, dict(record, lb=[11, 1, 1, 1, 1, 1]), "2025")
    pictures["/Im0"]["/SMask"]["value"] = b"changed digits"
    with pytest.raises(ValueError, match="graphic"):
        users.seneca_table(None, record, "2025")


def test_packaging_weights_vs_pie_and_fiscal_entries():
    a, b, c = R["user_check"].values()
    assert a["agree"] and not b["agree"] and c["agree"]
    assert b["pie_pct"] == a["pie_pct"] != round(b["table_share_pct"], 1)
    for old, new in ((a, b), (b, c)):
        assert (
            new["primary_lb"] - old["primary_lb"] == new["steel_change_lb"] + new["other_change_lb"]
        )
        assert new["other_change_lb"] < 0
    flow = R["screen"]["two_coatings_fiscal_ending_march_net_tons"]
    assert flow["2024"]["both"] < flow["2025"]["both"] > flow["2026"]["both"]
    assert a["steel_lb"] > b["steel_lb"] < c["steel_lb"]
    assert c["steel_change_lb"] == 39580112
    assert c["steel_change_pct"] == 25.556
    assert sum(v["all_steel_offset_months"] for v in flow.values()) == R["screen"]["offset_months"]


def test_petition_periods_do_not_overwrite_different_calendar_lengths():
    # The two shorter labels do not equal the date differences in the two opinions.
    case = R["seneca_orders"]
    assert case["116RS_separate_quantity_tons_unspecified"] == 3000
    assert case["requests_by_commerce_window_days"] == {
        "label": {"170": 2, "360": 6},
        "date_difference": {"171": 2, "360": 6},
    }
    first = "257423 Oct. 20, 2021 Apr. 9, 2022 Contested"
    window = "257423 April 9, 2022 (170 days)"
    with pytest.raises(ValueError, match="Incomplete"):
        users.order_windows(first, window)
    with pytest.raises(ValueError, match="Duplicate"):
        users.order_windows(first + "\n" + first, window)
    with pytest.raises(ValueError, match="Inconsistent"):
        users.order_windows(first, window.replace("257423", "257428"))


def test_reject_changed_issuer_overlap(monkeypatch):
    issuer = R["us_steel_north_america_thousand_net_tons_2019_to_2024"]
    assert issuer["packaging"][2] > issuer["packaging"][-1]
    assert issuer["transport"][2] < issuer["transport"][-1]
    data = (
        "North American Facilities Thousands of net tons 2024 2023 2022 2021 2020\n"
        "Containers and packaging 1 2 3 4 5\nDecember 2023 USS-UPI indefinitely idled"
    )
    monkeypatch.setattr(users, "pages", lambda path: lambda p: data)
    with pytest.raises(ValueError, match="overlapping vintages"):
        users.producer(balance.HERE, {"packaging": [1, 2, 3, 4, 5]})
