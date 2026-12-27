"""Exercise stock schedules, exact products and the two independent data readers."""

from fractions import Fraction
from itertools import combinations

import pytest
from window_trace import (
    INPUTS,
    MODEL,
    OUTPUT,
    SMALL,
    checks,
    compressors,
    comtrade,
    matching,
    reserve,
    results,
    un_file,
)

from data.evidence import read


def test_stock_extremes_by_enumerating_lost_units():
    # Give the early and late periods different gains. Enumerate all 2^n loss schedules.
    trials = 0
    for n in range(1, 10):
        for j in range(1, n + 1):
            periods = [j, n]
            gains = [j // 3, n // 2]
            path = {
                "through_month": [
                    {"exposed_pool": i, "outside_gain": s}
                    for i, s in zip(periods, gains, strict=True)
                ]
            }
            for k in range(n + 1):
                needs = []
                for lost in combinations(range(1, n + 1), k):
                    needs.append(max(0, sum(i <= j for i in lost) - gains[0], k - gains[1]))
                    trials += 1
                best, proportional, worst = reserve(path, Fraction(k, n))
                assert (best, worst) == (min(needs), max(needs))
                assert proportional in needs
    assert trials == 8194


def test_timing_and_threshold():
    rows = read(OUTPUT)["deadlines"]["ytd"]
    assert rows["first_binding_month"] == 3
    assert reserve(rows, Fraction(6, 100)) == [0, 14158, 207893]
    assert reserve(rows, Fraction(97043, 1853341))[1] == 1
    assert reserve(rows, Fraction(97042, 1853341))[1] == 0
    assert reserve(rows, Fraction(0)) == [0, 0, 0]
    with pytest.raises(ValueError):
        reserve(rows, Fraction(101, 100))


def test_no_silent_revision_or_negative_origin_remainder():
    a = {"total": 5, "thailand": 5, "indonesia": 0, "china": 0}
    b = dict(a, total=6, thailand=6)
    with pytest.raises(ValueError, match="decreasing"):
        checks([(a, b), (a, dict(b, thailand=5))])
    with pytest.raises(ValueError, match="origin"):
        checks([(a, dict(b, china=2))])


def test_archive_coverage_and_consistency():
    d = read(OUTPUT)
    assert d == results(d["observed"])
    paths = d["deadlines"]
    assert paths["ytd"] == paths["month"]
    assert {x["first_binding_month"] for x in paths.values()} == {3}
    assert [paths[k]["stock_at_6_percent"][1] for k in ("consumption", "monthly_un")] == [
        14400,
        17896,
    ]
    assert paths["ytd"]["through_month"][-1]["delta"]["total"] == -806122
    assert paths["monthly_un"]["through_month"][-1]["delta"]["total"] == -799364
    del d["observed"]["census"]["2502"]
    with pytest.raises(ValueError, match="period"):
        results(d["observed"])


def test_service_model_is_exact_and_counts_are_per_bill():
    specs = read(INPUTS)["specs"]
    prefix = "2022-04-01 A LG SOURCING INC 12900 kg 841510 "
    match = prefix + MODEL + " " + MODEL + " AW1222CW1W WINDOW AC PO.1"
    near = prefix.replace(" A ", " B ") + MODEL + "X WINDOW AC PO.2"
    out = matching([match, near], specs)
    assert out["model_bill_pairs"] == {MODEL: 1, "AW1222CW1W": 1}
    assert out["exact_bills"] == out["exact_mixed"] == 1
    assert out["capacity_screen"] == {"above": 1, "below": 1}
    with pytest.raises(ValueError, match="repeated"):
        matching([match, match], specs)
    with pytest.raises(ValueError, match="No exact"):
        matching([near], specs)
    with pytest.raises(ValueError, match="capacity"):
        matching([prefix + "AW9922CW1W"], specs)


def test_compressor_units_are_items():
    row = "841430 Refrigerating equipment 2025 Thailand 1,234.56 13 Item"
    both = row + " " + row.replace("Thailand", "Indonesia")
    assert compressors(both, 2025) == {"thailand": 13, "indonesia": 13}
    with pytest.raises(ValueError):
        compressors(both.replace("Item", "kg"), 2025)


def test_un_split_and_repeated_partner():
    assert un_file(202509) == "part-202509-3040.json"
    assert un_file(202609) == "stat-202609.json"
    line = dict(
        period=202509,
        reporterCode=842,
        flowCode="M",
        qtyUnitCode=5,
        partner2Code=-1,
        customsCode="-1",
        mosCode="-1",
        motCode=-1,
        freqCode="M",
        classificationCode="H6",
        typeCode="C",
        cmdCode=SMALL,
        partnerCode=764,
        qty=123,
    )
    doc = {
        "data": [line, dict(line, qty=2), dict(line, cmdCode="8415103080")],
        "count": 3,
        "error": "",
    }
    assert comtrade(doc, 202509)["thailand"] == 125
    for key, v in [("qty", 1.5), ("qtyUnitCode", 8), ("partnerCode", 0), ("flowCode", "X")]:
        with pytest.raises(ValueError):
            comtrade(dict(doc, data=[dict(line, **{key: v})], count=1), 202509)
    with pytest.raises(ValueError):
        comtrade(dict(doc, data=[line] * 500, count=500), 202509)


def test_scope_of_firm_evidence():
    ledger = read(INPUTS)
    assert len(ledger["documents"]) == 67
    assert all(s["document"] in ledger["documents"] for s in ledger["specs"].values())
    leads = read(INPUTS.with_name("window-leads.json"))["documents"]
    a, b = leads["april-2025"], leads["may-2026"]
    for k in ["item", "brand", "on_behalf_of", "description_code"]:
        assert a[k] == b[k]
    assert a["foreign_port"] != b["foreign_port"]
    assert "model" not in b and a["model"] != MODEL
    assert not set(leads).intersection(ledger["documents"])
