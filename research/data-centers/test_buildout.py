import sys
from datetime import date

import pytest
from build_inputs import numbers, quarters
from buildout import CUBIC_YARD, SHORT_TON, exposure, service_window, size, study
from ledger import HERE, read
from operators import contributions, peak_bounds

sys.path.insert(0, str(HERE.parent / "production-graph"))
from parts_model import requirements
from product_graph import records, walk


def test_report_and_rack_counts_match():
    edges, sources = records(centers=True)
    plain, _ = records()
    extra = set(edges) - set(plain)
    assert len(extra) == 32
    assert all(sources[e.source].startswith("https://") for e in extra)
    rack = "design:DGX GB200 NVL72"
    needs = requirements(edges, rack)
    inputs = read("build-inputs.json")["cases"]
    tech = inputs["dgx"]
    assert needs["part:GB200 compute tray"] == tech["trays"]
    assert needs["part:NVLink switch tray"] == tech["switch_trays"]
    assert needs["chip:Blackwell GPU"] == tech["trays"] * tech["gpus_per_tray"] == 72
    assert needs["part:5.5 kW PSU"] == 48
    assert needs["chip:Grace CPU"] == 36
    assert requirements(edges, "case:Axe Compute B300")["chip:B300 GPU"] == 2304
    assert (
        requirements(edges, "case:TeraWulf CB-4")["building:CB-4 42 MW hall"]
        * inputs["cb4"]["hall_mw"]
        == inputs["cb4"]["it_mw"]
    )
    assert "material:copper" not in needs
    assert any(e.end == "material:copper" for _, e in walk(edges, rack, 2))
    assert all(e.start != rack for e in plain)
    with pytest.raises(ValueError):
        records(date(2026, 1, 1), centers=True)


def test_sale_is_counted_once_and_never_as_an_incomplete_quarter():
    row = {
        "Chip manufacturer": "Nvidia",
        "Chip type": "A",
        "Start date": "2025-01-01",
        "End date": "2025-03-31",
        "Chip TDP (W)": "300",
        "Total TDP (W)": "600",
        "Number of Units": "2",
        "Incomplete": "",
    }
    q = quarters([row, {**row, "Incomplete": "True"}, {"Chip manufacturer": "Other"}])
    assert q["counts"]["2025-03-31"] == {"units": 2, "tdp_w": 600}
    assert q["incomplete_rows"] == 1
    with pytest.raises(ValueError):
        quarters([row, row])
    with pytest.raises(ValueError):
        quarters([{**row, "Total TDP (W)": "500"}])
    with pytest.raises(ValueError):
        numbers("Annual 12 Annual 13", r"Annual ([0-9]+)")


def test_uniform_sales_and_lag_boundaries():
    annual = {
        k: {"units": v, "tdp_w": v * 100}
        for k, v in [("2025-12-31", 92), ("2026-03-31", 90), ("2026-06-30", 91), ("2026-09-30", 92)]
    }
    for days in range(366):
        result = exposure(annual, days)
        assert result["units"] == 365
        assert result["in_transit_or_not_yet_active"] == days
    with pytest.raises(ValueError):
        exposure(annual, 366)


def test_observations_allow_many_installation_counts():
    feasible = [
        i
        for i in range(101)
        if any(w + i == 100 for w in range(101))
        and any(z + 60 == i for z in range(101))
        and i <= 90
    ]
    assert feasible == list(range(60, 91))


def test_build_model_and_units():
    data = read("build-inputs.json")
    assert study(data, read("references.json")) == read("build-results.json")
    dgx = data["cases"]["dgx"]
    assert size(dgx, 0.119, 1, 1.25, 0.5)["gpus"] == 0
    assert size(dgx, 0.120, 1, 1.25, 0.5)["gpus"] == 72
    assert size(dgx, 1000, 1, 1, 1)["facility_twh"] == 8.76
    assert pytest.approx(0.764554858) == CUBIC_YARD
    assert pytest.approx(0.90718474) == SHORT_TON
    with pytest.raises(ValueError):
        size(dgx, 100, 1, 0.95, 0.5)


def test_reconcile_operator_categories():
    data = read("operator-results.json")
    assert sum(data["meta_increment"]["change_mwh"].values()) == 6461254
    for key, v in data["water_2025_million_gallons"].items():
        assert key in {"google", "meta"} and 0 < v["consumed"] <= v["withdrawn"]
    fixed = dict.fromkeys(range(2021, 2026), 0)
    with pytest.raises(ValueError):
        contributions(fixed, fixed, fixed, [[10] * 5])


def test_operator_ledger_round_trips_through_json():
    import json

    other = dict.fromkeys(range(2021, 2026), 0)
    total = {**other, 2024: 12, 2025: 22}
    x = contributions(
        total, other, other, [[None, None, None, 12, 19], [None, None, None, None, 3]]
    )
    assert x == json.loads(json.dumps(x))
    assert x["share_pct"]["continuing_rows"] == 70
    assert x["new_rows"] == 1


def test_chennai_cohort_excludes_the_second_cluster():
    cohort = read("build-inputs.json")["cases"]["e2e_first_cluster"]
    tech = read("references.json")["e2e_first_cluster"]
    edges, _ = records(centers=True)
    counts = requirements(edges, "case:E2E Chennai B200 first cluster")
    assert counts["chip:B200 GPU"] == cohort["received"] == cohort["reported_live"] == 1024
    assert counts["part:BlueField-3"] == 256
    assert service_window(cohort, tech) == {
        "min_calendar_days_from_receipt": 105,
        "calendar_days_after_target": [31, 59],
    }
    with pytest.raises(ValueError):
        service_window(cohort, {**tech, "b200s_in_training_run": 2048})
    with pytest.raises(ValueError):
        service_window({**cohort, "announced_live_by": "2026-04-30"}, tech)


def test_approved_mw_and_noncoincident_peaks():
    # Equal individual peaks, very different common-hour maxima and total energy.
    from itertools import product

    examples = set()
    for loads in product(product(range(3), repeat=3), repeat=2):
        sums = [sum(hour) for hour in zip(*loads, strict=True)]
        bounds = peak_bounds(8, sum(map(max, loads)), len(sums))
        assert max(sums) <= bounds["sum_of_peaks_mw"]
        assert sum(sums) <= bounds["energy_ceiling_mwh"]
        if bounds["sum_of_peaks_mw"] == 4:
            examples.add((max(sums), sum(sums)))
    assert {(2, 4), (4, 12)} <= examples
    tx = read("operator-results.json")["ercot"]
    assert tx["approved_loads_nov_2026"] == peak_bounds(9456, 4833, 721)
    assert tx["proposals"]["expect_no_net_draw"] == 14
    with pytest.raises(ValueError):
        peak_bounds(0, 40, 720)
