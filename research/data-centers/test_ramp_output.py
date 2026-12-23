from dataclasses import replace

import pytest
from calendar_fleet import Generator
from ledger import read
from opening_output import site_groups
from ramp_output import (
    LAST,
    Plant,
    Site,
    analyze,
    commissioning,
    exclusion,
    monthly,
    profile,
    rescore,
    screen,
    summarize,
)

START = 2021 * 12 + 4  # May 2021


def site(rate, units=((START, 1000),), later=(), combined=True, months=24, frequency="M"):
    """Output is a chosen share of potential in each month after the start."""
    s = Site(combined, units, later, {}, {y: {frequency} for y in range(2021, 2026)}, 1200)
    output = {s.first + k: round(rate(k) * s.potential(s.first + k)) for k in range(months + 1)}
    return replace(s, output=output)


def test_potential_counts_half_the_entry_month_and_later_units():
    s = site(lambda k: 1, units=((START, 1000), (START + 2, 500)))
    assert s.potential(START - 1) == 0
    assert s.potential(START) == 1000 * 744 / 2
    assert s.potential(START + 1) == 1000 * 720
    assert s.potential(START + 2) == 1000 * 744 + 500 * 744 / 2
    assert s.staggered and s.summer == 1500
    assert s.potential(2024 * 12 + 1) == 1500 * 24 * 29


def test_known_linear_ramp_is_recovered():
    for ramp in (3, 6, 12):
        # Midpoint loading of month k on a line from zero at the end of the start month.
        s = site(lambda k, r=ramp: 0.8 * min(1, max(0, k - 0.5) / r))
        got = summarize(profile([s], 24))
        assert got["equivalent_linear_ramp_months"] == pytest.approx(ramp, abs=0.15)
        assert got["year_two_loading_pct"]["1-12"] == pytest.approx(80, abs=0.01)


def test_seasonal_output_without_a_ramp_shows_no_ramp():
    s = site(lambda k: 0.2 if k % 12 in (1, 2, 3) else 0.9)
    got = summarize(profile([s], 24))
    assert got["loading_pct"]["1-3"] < 21
    assert got["relative_to_year_two_pct"]["1-3"] == pytest.approx(100, abs=0.01)


def test_exclusions_keep_windows_complete():
    def flat(k):
        return 0.5

    assert exclusion(site(flat), 24) is None
    assert exclusion(site(flat, frequency="A"), 24) == "not_monthly_reporter"
    assert exclusion(site(flat, later=(START + 20,)), 12) is None
    assert exclusion(site(flat, later=(START + 18,)), 12) == "later_unit"
    assert exclusion(site(flat, months=20), 24) == "missing_month"
    recent = site(flat, units=((LAST - 11, 1000),))
    assert exclusion(replace(recent, frequency={2025: {"M"}}), 12) == "window_incomplete"
    zero = site(lambda k: 0)
    assert exclusion(zero, 24) is None  # A reported zero is an observation.


def test_monthly_rows_keep_blank_and_zero_apart():
    def row(pid, fuel, values, total):
        return (pid, fuel, 2021, total, *values, "M")

    rows = [
        row(1, "NG", [".", 0, 5, *["."] * 9], 5),
        row(1, "NG", [".", ".", 2, *["."] * 9], 2),
        row(1, "DFO", [9] * 12, 108),
        row(2, "NG", [1] * 12, 12),
    ]
    plants = monthly(rows, 2021, True)
    jan = 2021 * 12
    assert plants[1] == Plant(7000, {jan + 1: 0, jan + 2: 7000}, {"M"})
    with pytest.raises(ValueError):
        monthly(rows, 2020, True)


def test_screen_drops_prior_gas_and_finds_later_units():
    new = Generator(3, "1", 100, "NG", "gas", "OP", 2021, 5, "GT", 80, "")
    later = replace(new, code="2", year=2023, month=2)
    old = replace(new, plant=4, code="0", year=1999)
    now = site_groups([new, later, replace(new, plant=4), old, replace(new, plant=5)])
    plant = Plant(9, {START: 9}, {"M"})
    made = {y: {3: plant, 4: plant, 5: plant} for y in range(2021, 2027)} | {2020: {5: plant}}
    lists = {y: now for y in range(2022, 2027)} | {2020: {}, 2021: {}}
    ((found, annual),) = screen(2021, lists, made)
    assert annual == 9 and not found.combined
    assert found.units == ((START, 80),)
    assert found.later == (2023 * 12 + 1,)


def test_test_power_is_separate():
    s = site(lambda k: 0.5)
    s = replace(s, output={**s.output, START - 1: 77})
    assert commissioning([s]) == {
        "monthly_reporters": 1,
        "sites_with_positive_output": 1,
        "net_kwh": 77,
    }
    assert profile([s], 12)["0"]["net_kwh"] == s.output[START]
    both = analyze([s, s, *[site(lambda k: 0.1, combined=False)] * 2])
    assert both["combined_cycle"]["balanced_24"]["sites"] == 2


def test_saved_totals_rescore_and_reconcile():
    saved = read("ramp-output.json")
    assert rescore(saved) == saved
    annual = read("output-results.json")["full_years_pooled"]
    combined = saved["combined_cycle"]["all_sites"]
    simple = saved["simple_cycle"]["all_sites"]
    assert combined["sites"] == annual["including_combined_cycle"]["plants"]
    assert combined["sites"] + simple["sites"] == annual["new_turbine_sites"]["plants"]
    for row in saved.values():
        for n in ("12", "24"):
            part = row["balanced_" + n]
            assert sum(part["screen_sites"].values()) == row["all_sites"]["sites"]
            assert {part["months"][str(k)]["sites"] for k in range(1, int(n) + 1)} == {
                part["sites"]
            }
