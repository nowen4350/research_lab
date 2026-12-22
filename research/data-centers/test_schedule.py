from dataclasses import replace

import pytest
from inventory import Outcome, Unit, match, rows
from ledger import HERE, digest, read
from openpyxl import Workbook
from schedule import fit, freeze, interval, predictions, score, summarize


def plan(code="01", plant=10, **kwargs):
    return replace(Unit(plant, code, 1000, "SUN", "Solar Photovoltaic", "V", 2024, 5), **kwargs)


def paired(p):
    return Outcome(p, "operating", replace(p, status="OP"))


def test_plant_code_and_fuel_must_match():
    p = plan()
    op = replace(p, status="OP")
    for operating, pending, answer in [
        ([op], [], "operating"),
        ([replace(op, plant=9)], [], "unmatched"),
        ([replace(op, code="1")], [], "unmatched"),
        ([replace(op, fuel="NG")], [], "changed_fuel"),
        ([replace(op, status="SB")], [], "listed_other_status"),
        ([op, op], [], "ambiguous"),
        ([op], [p], "ambiguous"),
        ([], [p], "still_planned"),
    ]:
        (row,) = match([p], operating, pending)
        assert row.category == answer


def test_planned_weights_and_dates():
    late = plan("a", kw=900)
    early = plan("b", kw=1200)
    miss = plan("c", kw=300)
    matched = list(
        match(
            [late, early, miss],
            [
                replace(late, status="OP", month=10, kw=800),
                replace(early, status="OP", year=2023, month=12, kw=1100),
            ],
            [],
        )
    )
    summary = summarize(matched)["generation"]
    assert summary["planned_mw"] == 2.4
    assert summary["confirmed_mw"] == 2.1
    assert summary["by_original_month_mw"] == summary["earlier_year_mw"] == 1.2
    assert summary["reported_size_mw"] == 1.9
    assert summary["retained_90pct_mw"] == 1.2
    assert summary["other_mw"] == {"unmatched": 0.3}


def test_storage_and_fallback():
    storage = [
        plan(code, tech=tech, fuel=fuel)
        for code, tech, fuel in [
            ("A", "Batteries", "UNK"),
            ("B", "Hydroelectric Pumped Storage", "WAT"),
            ("C", "other", "MWH"),
        ]
    ]
    training = [paired(plan(kw=3000)), Outcome(plan("b", status="TS"), "unmatched")]
    rates = fit(training)
    assert rates == {"advanced": 0.75, "all": 0.75}
    proposed = plan("c", status="U")
    forecasts = predictions(storage + [proposed], rates)
    assert forecasts == {proposed.key: {"history": 0.75, "schedule": 1.0, "stage": 0.75}}
    assert summarize(training + list(map(paired, storage)))["generation"]["units"] == 2


def test_perfect_and_uninformative_forecasts():
    first = plan()
    second = plan("b", plant=11, status="P")
    outcomes = [paired(first), Outcome(second, "still_planned")]
    perfect = predictions([first, second], fit(outcomes))
    s = score(outcomes, perfect)
    # With only two plants the bootstrap can select only successes.
    assert not s["criterion_met"] and s["plants"] == 2
    assert s["stage_minus"]["schedule"]["interval"][1] == 0
    outcomes += [paired(plan("a", plant=11)), Outcome(plan("b", status="P"), "still_planned")]
    all_plans = [o.plan for o in outcomes]
    assert score(outcomes, predictions(all_plans, fit(outcomes)))["criterion_met"]
    assert s["brier"] == {"schedule": 0.5, "history": 0.25, "stage": 0}
    constant = predictions(all_plans, {"all": 0.5})
    assert not score(outcomes, constant)["criterion_met"]
    assert interval([(10, -5), (20, -10)]) == [-0.5, -0.5]


def test_guard_ambiguous_or_empty_forecasts():
    with pytest.raises(ValueError, match="Ambiguous"):
        predictions([plan(), plan()], {"all": 0.1})
    with pytest.raises(ValueError, match="Empty"):
        predictions([plan(fuel="MWH")], {"all": 0.1})
    with pytest.raises(ValueError, match="training"):
        fit([])
    with pytest.raises(ValueError, match="clusters"):
        interval([(100, -5)])


def test_forecast_seal_is_order_independent_but_weight_sensitive():
    a, b = plan(), plan("b", status="P")

    def locked(plans):
        return freeze(plans, {"all": 0.5}, predictions(plans, {"all": 0.5}))

    assert locked([b, a]) == locked([a, b])
    assert locked([a, b]) != locked([a, replace(b, kw=999)])


def test_sheet_preserves_codes_and_blank_pending():
    sheet = Workbook().active
    sheet.title = "Planned"
    sheet.append(["Inventory for December 2024"])
    sheet.append([])
    sheet.append(
        [
            "Status",
            "Generator ID",
            "Plant ID",
            "Nameplate Capacity (MW)",
            "Technology",
            "Energy Source Code",
            "Planned Operation Month",
            "Planned Operation Year",
        ]
    )
    sheet.append(["(U) abc", "02", 102, 1.34, "Wind", "WND", 4, 2025])
    sheet.append(["(P) abc", "03", 103, " ", "Wind", "WND", 5, 2025])
    sheet.append(["end"])
    a, b = rows(sheet, "December 2024")
    assert a.key == (102, "02") and a.kw == 1340 and a.stage == "started"
    assert b.kw == 0 and b.stage == "earlier_or_other"
    with pytest.raises(ValueError, match="vintage"):
        list(rows(sheet, "December 2025"))


def test_fixed_inputs():
    files = read("grid-files.json")
    assert len(files) == 8
    assert all(file["url"].startswith("https://www.eia.gov/") for file in files.values())
    lock = read("grid-lock.json")
    assert lock["test_year"] == 2026
    assert all(digest(HERE / path) == sha for path, sha in lock["sha256"].items())
