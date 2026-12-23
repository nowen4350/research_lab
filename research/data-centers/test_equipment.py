"""Boundary and reconciliation checks for the equipment and power comparison."""

from dataclasses import replace
from datetime import date

import pytest
from build_pace import timetable
from calendar_fleet import Generator
from cc_dispatch import changing_sites, common
from equipment_inputs import exposure, schedule, visible
from gpu_power import active_fraction, calculate, fiscal_calendar, reported, scaled
from ledger import read
from power_gate import energy, factory, mobile, rate, run, visibility
from ramp_output import Plant

G = Generator(1, "a", 1200, "NG", "gas", "OP", 2010, 1, "CT", 1000, "")
TARGETS = {"2026": 20, "2028": 24, "2030": 30}


def test_91_days_in_fiscal_sales_mixture():
    q = read("equipment-inputs.json")["epoch"]
    a, b = date(2026, 1, 26), date(2026, 4, 26)
    daily = fiscal_calendar(q, a, b)
    assert len(daily) == 91
    actual = sum(x["B200"][0] for x in daily.values())
    assert actual == pytest.approx(347540 * 65 / 90 + 223383 * 26 / 91)
    with pytest.raises(ValueError, match="Incomplete"):
        fiscal_calendar(q, date(2025, 12, 31), b)
    q["2026-06-30"]["start"] = "2026-03-31"
    with pytest.raises(ValueError, match="Overlapping"):
        fiscal_calendar(q, a, b)


def test_estimate_uses_compute_once_and_excludes_announcements():
    e = read("equipment-evidence.json")
    x = read("equipment-inputs.json")
    rates, stats = reported(e)
    assert stats["colossus_approx_units"] == 320000 and rates["GB300"] == 2
    assert stats["core_leased_less_billable_mw"] == 635
    v = calculate(x, e)
    e["spacex"]["future_gb300_minimum_excluded"] *= 3
    e["nvidia"]["data_center_usd_bn"] += 2
    e["nvidia"]["network_usd_bn"] += 2
    assert calculate(x, e) == v
    e["spacex"]["online"].append(e["spacex"]["online"][0])
    with pytest.raises(ValueError, match="Duplicate"):
        reported(e)


def test_power_units_and_assumptions():
    # 1m GPUs, 2 kW each, $40k apiece.
    v = scaled(1000000, 2, 40000, 40, 1, 1, pue=1.2, draw=0.5)
    assert v == {"units": 1000000, "compute_gw": 2, "facility_gw": 2.4, "annual_twh": 10.512}
    assert scaled(1000000, 2, 40000, 40, 1, 2)["units"] == 500000
    with pytest.raises(ValueError):
        scaled(1, 1, 1, 40, 1.1, 1)


def test_leap_day_and_inactive_equipment():
    batches = {date(2024, 1, 1): 1, date(2024, 12, 31): 2}
    assert active_fraction(batches, 2024, 0) == pytest.approx((366 + 2) / 1098)
    assert active_fraction(batches, 2024, 366) == 0
    assert active_fraction(batches, 2025, 0) == 1


def test_prior_visibility_requires_unambiguous_identity_not_date():
    old = replace(G, year=2022)
    assert visible([old]) == {G.key}
    assert visible([old, replace(old, mover="CA")]) == set()
    late = replace(G, code="b", kw=300)
    item = exposure([G, late], {G.key}, {late.key})
    assert item["visible_kw"] == {"one_only": 1200, "two_only": 300}
    assert visibility([item])["prior_pct"] == 80
    with pytest.raises(ValueError):
        exposure([G, G], set(), set())


def test_separate_steam_section_and_zero_ratings():
    v = schedule([G, replace(G, mover="CA", code="b"), replace(G, mover="GT", code="c")])
    assert set(v) == {"steam_section", "simple_cycle", "combined_cycle"}
    assert v["simple_cycle"]["summer_kw"][0] == 1000
    with pytest.raises(ValueError):
        schedule([replace(G, summer_kw=0)])


def test_delays_clip_at_year_end_and_count_half_month():
    starts = [0] * 11 + [1000000]
    assert energy(starts, [1] * 12, 1) == 0
    assert energy(starts, [1] * 12, 0) == pytest.approx(31 * 12 * 0.95 / 1000)
    starts = list(range(0, 1200000, 100000))
    assert energy(starts, [0.6] * 12, 0) == pytest.approx(timetable(starts, 0.5, 0.6))
    assert energy(starts, [1] + [0] * 11, 0) == pytest.approx(
        sum(energy([0] * i + [s] + [0] * (11 - i), [1] + [0] * 11, 0) for i, s in enumerate(starts))
    )


def test_no_future_factory_capacity_or_double_wait():
    assert rate(11, TARGETS, 6) == 20
    assert rate(18, TARGETS, 6) == 24
    assert rate(48, TARGETS, 12) == 30
    assert rate(12, TARGETS, 12) < rate(12, TARGETS, 6)
    out = factory(5, TARGETS, 1, 0, 24, 6)
    assert out["shipment_complete"] == "2027-03"
    assert out["first_possible_start"] == "2029-01"
    assert out["max_entered_gw_2027"] == 0
    assert factory(5, TARGETS, 0.1, 36, 24, 12)["first_possible_start"] == "2032-01"
    assert factory(5, TARGETS, 0, 0, 0, 6)["first_possible_start"] is None


def test_factory_capacity_and_site_readiness_both_bind():
    assert factory(5, TARGETS, 1, 0, 0, 6)["max_entered_gw_2027"] == 5
    assert factory(5, TARGETS, 0.1, 0, 0, 6)["max_entered_gw_2027"] == 2
    assert factory(5, TARGETS, 1, 0, 0, 6, site_ready=12)["max_entered_gw_2027"] == 0
    with pytest.raises(ValueError):
        factory(1, TARGETS, 2, 0, 1, 6)


def test_drop_retirements_and_new_gas_at_the_same_plant():
    a = {"Plant ID": 7, "Energy Source Code": "NG", "Planned Retirement Year": 2027}
    b = {"Plant ID": 9, "Energy Source Code": "NG", "Planned Operation Year": 2027}
    assert changing_sites(
        [
            ("Operating", a),
            ("Planned", b),
            ("Operating", dict(a, **{"Plant ID": 11, "Planned Retirement Year": 2028})),
            ("Planned", dict(b, **{"Plant ID": 12, "Energy Source Code": "SUN"})),
        ]
    ) == {7, 9}


def test_comparison_is_a_common_cohort_with_zeros_and_blank_exclusions():
    years = (2022, 2023, 2024)
    inv = {y: {i: [replace(G, plant=i)] for i in range(1, 6)} for y in years}
    output = {
        y: {i: Plant(0, {y * 12 + m: 0 for m in range(10)}, {"M"}) for i in range(1, 6)}
        for y in years
    }
    inv[2024][2] = [replace(G, plant=2, kw=1400)]
    del output[2023][3].months[2023 * 12]
    output[2022][4].frequency = {"A"}
    result = common(inv, output, {5}, years)
    assert result["sites"] == 1 and result["summer_kw"] == 1000
    assert result["by_year"]["2024"]["hours"] == 7320
    with pytest.raises(ValueError):
        common(inv, output, {1, 5}, years)


def test_mobile_units_round_up_and_pay_delivery_losses():
    assert mobile(0, 30, 0.6, 8760) == 0
    assert mobile(30 * 8760 / 1e6, 30, 1, 8760) == 2
    assert mobile(1, 30, 1, 4000) > mobile(1, 30, 1, 8000)
    with pytest.raises(ValueError):
        mobile(1, 30, 1, 0)


def test_existing_supply_already_counts_new_starts():
    v = run()
    assert v["balance"]["residual_delivered_twh"] == round(103.674 - 87.287, 3)
    assert v["balance"]["earlier_openings_twh"] == 79.911
    assert (
        v["schedules"]["history_twh_delay_3m"]["turbines_and_steam"]
        < v["schedules"]["history_twh_delay_0m"]["turbines_and_steam"]
    )
