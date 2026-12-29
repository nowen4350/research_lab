"""Cross-check publisher versions, time alignment, manual reading and counterexamples."""

import json
from datetime import datetime
from hashlib import sha256
from types import SimpleNamespace

import pytest
import steel_balance as balance
import steel_balance_trade as trade
import steel_balance_users as users

R = json.loads(balance.PUBLIC.read_bytes())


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
