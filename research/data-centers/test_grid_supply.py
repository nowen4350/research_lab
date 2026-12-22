from dataclasses import replace

import pytest
from inventory import Unit
from ledger import read
from pipeline import compare
from power_inputs import aggregate, fraction
from supply import delivered, flows, scenario, total


def test_partial_calendar_and_delay():
    assert fraction(2029, 12) == 1
    assert fraction(2030, 1) == 11 / 12
    assert fraction(2029, 6, delay=1) == 0.5
    assert fraction(2030, 12) == fraction(2031, 6) == 0
    with pytest.raises(ValueError):
        fraction(2020, 0)


def entry(i, status, role, tech="Solar Photovoltaic", year=2030, month=3):
    return {
        "Plant ID": "1",
        "Generator ID": str(i),
        "Status": f"({status})",
        role + " Year": year,
        role + " Month": month,
        "Technology": tech,
        "Net Summer Capacity (MW)": 12,
        "Nameplate Capacity (MW)": 15,
        "Energy Source Code": "MWH" if tech == "Batteries" else "SUN",
    }


def test_summer_capacity_and_separate_storage():
    op = entry(1, "OP", "Planned Retirement")
    build = entry(2, "V", "Planned Operation")
    storage = entry(3, "U", "Planned Operation", "Batteries")
    waiting = entry(4, "L", "Planned Operation", month=10)
    offline = entry(5, "OA", "Planned Retirement", year=2033)
    missing = entry(6, "OP", "Planned Retirement")
    missing["Net Summer Capacity (MW)"] = " "
    fleet, counts = aggregate(
        [
            (False, op),
            (True, build),
            (True, storage),
            (True, waiting),
            (False, offline),
            (False, missing),
        ]
    )
    pv = fleet["solar_pv"]
    assert pv["operating"] == 12
    assert pv["return_2030"] == 12
    assert pv["retire_2030"] == 9
    assert pv["new"] == 24
    assert pv["new_2030"] == 11
    assert pv["late_2030"] == 0
    assert pv["started_2030"] == 9
    assert counts["their_nameplate_mw"] == 15
    assert counts["plans_storage_mw"] == 12
    with pytest.raises(ValueError):
        aggregate([(False, op), (False, op)])


def test_energy_change_net_of_retirements():
    data = {
        "observed_mw_and_cf": {"gas_cc": {"2024": {"summer_mw": 2000}, "2025": {"cf_pct": 50}}},
        "net_summer_mw": {"gas_cc": {"operating": 2000, "new_2030": 2000, "retire_2030": 1000}},
    }
    assert delivered(1000, 100, 1) == 8.76
    assert total(flows(data, delivery=1)) == pytest.approx(4.38)
    assert total(flows(data, delivery=1, cc_points=10)) == pytest.approx(8.76 * 0.8)
    assert total(flows(data, plans=None)) == pytest.approx(-4.38 * 0.95)
    with pytest.raises(ValueError):
        delivered(1, 100.01)


def test_plan_coverage_has_two_denominators():
    p = Unit(1, "01", 1000, "NG", "Gas", "V", 2026, 9)
    op = replace(p, status="OP", kw=800)
    new = [op, replace(op, code="02"), replace(op, plant=3), replace(op, plant=4, fuel="MWH")]
    latest = {"Operating": new, "Planned": []}
    row = compare([p, replace(p, plant=9)], latest, 2025)["all"]
    assert row["scheduled"] == 2 and row["confirmed_plan_size"] == 1
    assert row["starts"] == 2.4 and row["listed"] == 0.8
    assert row["other_key_or_fuel"] == row["plant_absent_from_plans"] == 0.8
    with pytest.raises(ValueError):
        compare([p, p], latest, 2025)


def test_cross_check_reported_capacity():
    power = read("power-inputs.json")
    assert scenario(power) == read("supply-results.json")
    plans = read("pipeline-results.json")
    annual = plans["fixed_2026"]
    assert len({a["all"]["starts"] for a in annual.values()}) == 1
    cohort = read("grid-results.json")["test"]
    assert annual["2025"] == plans["since_vintage"]["2025"]
    assert annual["2025"]["all"]["confirmed_plan_size"] == cohort["confirmed_mw"]
    assert annual["2025"]["all"]["scheduled"] == cohort["planned_mw"]
    assert cohort["criterion_met"] and cohort["stage_minus"]["history"]["interval"][1] < 0
