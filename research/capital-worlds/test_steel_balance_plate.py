"""Discontinued reporting, scope, rounding, timing and source-vintage breaks."""

import json
from itertools import product

import pytest
import steel_balance as study
import steel_balance_plate as plate

R = json.loads(study.PUBLIC.read_bytes())["tinplate"]


def test_issues_used_by_period_and_overlap_are_pinned():
    used = {*plate.SOURCES, *plate.EVENTS, *(t - 100 for t in plate.EVENTS), 202501}
    files = study.pins()
    for t in used:
        assert str(study.NEW / f"tin{t}.pdf") in files
    assert len(used) == 15


def test_table_stop_preempts_printed_zero():
    assert plate.observation("April 29,000 122 r 4.2 r 35,500", 202404) == plate.Plate(
        29_000_000, 35_500_000
    )
    assert plate.observation("May 31,700 136 r 4.3 r 0", 202405).shipments is None
    assert plate.observation("June 33,000 149 4.5 NA", 202506).shipments is None
    assert plate.observation("June 33,000 149 4.5", 202506, column=False).shipments is None
    for row, t in (
        ("April 29,000 122 4.2 0", 202404),
        ("May 31,700 136 4.3 100", 202405),
        ("May 31,700 136 4.3 NA", 202504),
        ("April 1,345 12 5.0 NA", 202304),
    ):
        with pytest.raises(ValueError):
            plate.observation(row, t)


def test_earliest_and_latest_feasible_gross_change():
    assert plate.radius(108_000_000) == 500_000
    assert plate.radius(80_800_000) == 50_000
    outcomes = [
        -1200 - e1 + e0 + q0 + q1
        for e0, e1, q0, q1 in product(range(13), range(27), [-50, 50], [-500, 500])
    ]
    assert [min(outcomes), max(outcomes)] == plate.export_range(-1200, 82_300, 901_000, 12, 26)
    with pytest.raises(ValueError):
        plate.export_range(80, 1000, 2000, 10, 2001)


def test_unestimated_monthly_tin_weights_only(tmp_path):
    test = tmp_path / "ex.json"
    row = {
        "period": "202106",
        "reporterCode": 842,
        "partnerCode": 0,
        "partner2Code": 0,
        "flowCode": "X",
        "motCode": 0,
        "customsCode": "C00",
        "typeCode": "C",
        "freqCode": "M",
        "classificationCode": "H5",
        "qtyUnitCode": 8,
        "isOriginalClassification": True,
        "isQtyEstimated": False,
        "isNetWgtEstimated": False,
        "isAggregate": True,
        "isReported": False,
        "qty": 661,
        "netWgt": 661,
    }
    data = [dict(row, cmdCode=x) for x in ("721011", "721012", "721210")]

    def save(rows):
        test.write_text(json.dumps({"data": rows, "count": len(rows)}))

    save([*data, {"cmdCode": "721050", "isNetWgtEstimated": True}])
    assert plate.exports(test, 202106) == 1983
    for wrong in (
        data[:2],
        data + [data[0]],
        [dict(data[0], isNetWgtEstimated=True), *data[1:]],
        [dict(data[0], partnerCode=156), *data[1:]],
    ):
        save(wrong)
        with pytest.raises(ValueError):
            plate.exports(test, 202106)


def test_same_product_reversals_and_reporting_gap():
    june, april, late = R["cases_kg"].values()
    for a in (june, april):
        assert a["china"] < 0 < a["combined"]
        assert a["plus_shipments"] == a["combined"] + a["shipment_change"]
        lo, hi = a["if_export_overlap_and_rounding"]
        assert lo <= a["subtract_full_export_change"] <= hi < 0
        assert a["plus_production_period_issue"] > 0
    assert april["plus_production_year_end_issue"] < 0
    assert late["combined"] > 0 and late["plus_shipments"] is None
    assert june["trailing_gross_change"]["3"] < 0 < june["trailing_gross_change"]["6"]
    assert max(april["trailing_gross_change"].values()) < 0


def test_full_counterexamples_and_missing_denominators():
    all_cases = R["c29_comparisons"]
    assert all_cases["original"]["possible_falls"] == [6, 11]
    assert all_cases["original_and_plate_offsets"]["possible_falls"] == [2, 3]
    assert all_cases["plate_offsets"]["gross_fell"] == 5
    assert all_cases["plate_offsets"]["observed"] == 10
    groups = ["plate_offsets", "plate_china_down_imports_down", "plate_china_not_down"]
    for k in ("months", "observed", "gross_fell", "if_production_instead_fell_same_sample"):
        assert sum(all_cases[g][k] for g in groups) == all_cases["all"][k]
    assert (
        all_cases["plate_china_down_imports_down"]["observed"]
        - all_cases["plate_china_down_imports_down"]["gross_fell"]
        == 4
    )
