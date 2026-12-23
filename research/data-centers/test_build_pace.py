from copy import deepcopy
from dataclasses import replace
from itertools import combinations_with_replacement, product

import pytest
from build_pace import (
    annual_twh,
    changes,
    closing_fraction,
    cohorts,
    date_sensitivity,
    experiment,
    exposure,
    maximum_growth,
    opening,
    sustainable_rate,
    timetable,
)
from calendar_fleet import (
    Generator,
    cohort,
    compare,
    december_gas,
    gas,
    generation,
    observe,
    turbines,
)
from gas_schedule import backtest, predict
from inventory import match
from ledger import HERE, digest, read
from outlook_inputs import annual
from utility_track import july


@pytest.mark.parametrize("ramp", [0, 3, 6, 12, 18, 24, 60, 96])
def test_opening_integral_against_independent_midpoint_grid(ramp):
    # One axis samples opening dates and the other samples billing dates.
    count = 100
    for age in (0, 1, 2, 5, 9):

        def fraction(i, j, age=age):
            elapsed = age + (j - i) / count
            if not ramp:
                return 1 if elapsed > 0 else 0.5 if elapsed == 0 else 0
            return max(0, min(1, elapsed * 12 / ramp))

        observed = sum(fraction(i, j) for i in range(count) for j in range(count)) / count**2
        assert exposure(age, ramp) == pytest.approx(observed, abs=0.0001)


def test_cohort_growth_with_ramp_and_retirement():
    # Check the Lean identity across all 81 short profiles including reversals.
    for profile in product([0, 0.5, 1], repeat=4):
        use = cohorts([30] * 4, profile, 0.8)
        assert changes(use) == pytest.approx([annual_twh(30, 0.8) * v for v in profile])
    # 16 opening schedules and 15 monotone profiles under the growth-floor hypotheses.
    for mix in product([30, 45], repeat=4):
        for profile in combinations_with_replacement([0, 0.5, 1], 4):
            observed = changes(cohorts(mix, profile, 0.8))
            assert all(
                delta + 1e-9 >= 210.24 * v for v, delta in zip(profile, observed, strict=True)
            )
    assert changes(cohorts([30, 30], [1, 0.4], 0.8))[1] < 210.24
    assert changes(cohorts([30, 0], [1, 1], 0.8))[1] == 0


def test_prior_year_and_draw_units():
    profile = [exposure(t, 12) for t in range(3)]
    assert profile == pytest.approx([1 / 6, 5 / 6, 1])
    assert annual_twh(1, 0.8) * 1000 == pytest.approx(7008)
    assert changes(cohorts([30] * 3, profile, 0.8)) == pytest.approx([35.04, 175.2, 210.24])
    assert changes(cohorts([5, 30], profile, 0.8))[-1] == pytest.approx(58.4)
    assert annual_twh(30, 1) == pytest.approx(262.8)
    assert annual_twh(30, 0.8, 1.2) * profile[0] == pytest.approx(42.048)
    with pytest.raises(ValueError):
        cohorts([1, 1], [1], 1)
    with pytest.raises(ValueError):
        exposure(0, -1)
    with pytest.raises(ValueError):
        annual_twh(1, 1.01)


def test_dates_and_loss_once():
    dec = [0] * 11 + [1_000_000]
    assert timetable(dec, 0) == 0
    assert timetable(dec, 1, delivery=1) == pytest.approx(0.744)
    assert timetable(dec, 0.5, 0.6) == pytest.approx(0.744 / 2 * 0.6 * 0.95)
    assert timetable(dec[::-1], 1) == pytest.approx(8.76 * 0.95)
    with pytest.raises(ValueError):
        timetable(dec[:11], 1)
    with pytest.raises(ValueError):
        maximum_growth({"1990": 0, "1992": 1}, 1)


def test_steo_requires_twelve_quarters_and_three_years():
    label = "Coal"
    row = "Coal ........ 1,200.0 " + "1 " * 11 + "8 7 -6 "
    assert annual(row, label) == [8, 7, -6]
    for broken in [row + row, row.split(" ", 3)[-1], row.replace("1,200.0 ", "")]:
        with pytest.raises(ValueError):
            annual(broken, label)


def unit(code="01", **kwargs):
    return replace(
        Generator(3, code, 100000, "NG", "gas", "U", 2027, 12, "GT", 90000, "PJM"), **kwargs
    )


def test_machine_status_and_source_are_separate():
    assert all(turbines(unit(mover=m)) for m in ("GT", "CT", "CS"))
    for mover in ("CA", "IC", "ST", "FC"):
        p = unit(mover=mover)
        assert gas(p) and generation(p) and not turbines(p)
    storage = unit(fuel="MWH")
    assert not generation(storage)
    with pytest.raises(ValueError):
        cohort([unit(), unit()], 2027)


def test_start_year_revisions_and_changed_capacity():
    plans = [unit(), unit("2", status="P"), unit("3"), unit("4")]
    a, b, c, d = [replace(x, status="OP") for x in plans]
    early = observe(plans, {"Planned": [b], "Operating": [a, c, replace(d, year=2026)]}, 2027)
    corrected = observe(
        plans,
        {
            "Planned": [],
            "Operating": [
                replace(a, kw=70_000),
                b,
                replace(c, year=2028),
                replace(d, year=2026),
                unit("1", status="OP"),
            ],
        },
        2027,
    )
    gas_row = compare(early, corrected, 2027)["gas"]
    assert gas_row["first_match"] == 200000
    assert gas_row["revised_match"] == {"begun": 100000, "earlier": 100000}
    assert gas_row["revised_match_actual_size"] == 170000
    assert gas_row["revised_gross"] == 270000
    # The additional code "1" cannot match "01". Cross-year OP starts earn no credit.
    assert december_gas(corrected[0])["destinations"] == {
        "earlier": 100000,
        "later": 100000,
        "in_year": 200000,
    }
    repeated = december_gas(
        list(match([unit(year=2026)], [a], [])) + list(match([unit()], [a], []))
    )
    assert (
        repeated["rows"],
        repeated["plants"],
        repeated["plant_years"],
        repeated["unique_keys"],
    ) == (2, 1, 2, 1)


def test_fit_respects_publication_lag_and_original_weights():
    def pair(hit):
        return {
            "scheduled": {"begun": 50, "earlier": 50},
            "revised_match": {"begun": hit, "earlier": 0},
        }

    old = pair(40)
    assert predict([old], {"begun": 100, "earlier": 0}) == {"full": 100, "stage": 80, "pooled": 40}
    rows = {2020: old, 2021: pair(0), 2022: pair(0)}
    assert backtest(rows)[0]["2022"]["stage"] == 40
    assert backtest({**rows, 2021: pair(49)})[0]["2022"]["stage"] == 40
    with pytest.raises(ValueError):
        predict([pair(51)], old["scheduled"])


def test_actual_rollups_and_repeated_keys():
    data = read("calendar-results.json")
    dec = data["december_gas_history"]
    assert dec["plants"] == 19 and dec["plant_years"] == 20
    assert dec["scheduled"] == sum(dec["destinations"].values())
    assert dec["matched"] == dec["largest_hit"] == dec["destinations"]["in_year"]
    for name in ["generation", "gas", "turbine_units"]:
        rows = [v[name] for v in data["completed_years"].values()]
        assert len(rows) == 7
        for r in rows:
            assert (
                r["by_original_month"]
                <= sum(r["revised_match"].values())
                <= sum(r["scheduled"].values())
            )
            assert r["revised_match_actual_size"] <= r["revised_gross"]
        if name == "gas":
            assert dec["scheduled"] == sum(r["december_plan"] for r in rows)
            assert dec["matched"] == sum(r["december_match"] for r in rows)
    scheduled = data["scheduled_2027"]
    assert scheduled["generation"]["nameplate"] == sum(
        scheduled[g]["nameplate"] for g in ("gas", "wind", "solar", "other")
    )
    assert (
        sum(r["nameplate"] for r in data["gas_by_prime_mover"].values())
        == scheduled["gas"]["nameplate"]
    )
    for g, months in data["schedule_2027_summer_by_month"].items():
        assert sum(months) == scheduled[g]["summer"]


def test_utility_forecasts_keep_first_and_latest_revisions():
    s = read("utility-results.json")
    f = s["novec_next_july"]
    assert f["2024"]["centers"]["actual_first"] == 55
    assert f["2024"]["centers"]["actual_2026_edition"] == 58
    assert f["2026"]["coincident_mw"]["base_revision"] == -3
    assert f["2026"]["coincident_mw"]["actual_increase"] == 466
    assert s["novec_july_2027_mw"]["previous_change_baseline"] == 2316
    assert "2026" not in s["dom_prior_year_billing_mw"]
    with pytest.raises(ValueError):
        july("Actual Forecast Jul 2026", 2026)


def test_date_shift_uses_summer_rating_and_preserves_inventory():
    data = read("calendar-results.json")
    copy = deepcopy(data)
    base = timetable(data["schedule_2027_summer_by_month"]["gas"], 0.5)
    other = date_sensitivity(data)
    assert data == copy
    assert other["if_two_sites_defer_twh"] < base < other["also_move_yates_to_may_august_twh"]
    assert other["remaining_nameplate_gw"] == pytest.approx(12.4875 - 2.0726)
    assert other["if_two_sites_defer_twh"] == pytest.approx(
        base - 1.5615 * 0.95 * 31 * 12 / 1000, abs=0.00005
    )


def test_closing_draw_is_not_average_energy_or_mature_load():
    assert [closing_fraction(m) for m in (0, 6, 12, 24)] == [1, 0.75, 0.5, 0.25]
    with pytest.raises(ValueError):
        closing_fraction(-1)
    site = experiment(30, 5, 12, 0.8, 1)
    assert site["annual_growth_twh_from_these_cohorts"][0] == 58.4
    assert site["new_cohort_closing_draw_gw"] == 12
    case = opening(34, 1.2, 38, 57)
    assert case["mature_average_gw"] == 32.64
    year = case["twelve_month_ramp"]
    assert year["closing_draw_gw"] == 16.32
    assert year["opening_year_twh"] == pytest.approx(16.32 * 8760 / 3 / 1000)
    assert year["older_dc_growth_to_match_two_thirds_twh"] < 0
    assert year["opening_year_twh"] + year["all_other_growth_to_match_steo_twh"] == pytest.approx(
        57
    )


def test_pending_2027_forecasts_and_protocol_are_sealed():
    lock = read("targets-lock.json")
    assert len(lock["sha256"]) == 15
    assert lock["sha256"] == {name: digest(HERE / name) for name in lock["sha256"]}
    assert lock["gas_schedule_original_kw"] == read("gas-results.json")["gas"]["forecast_2027"]
    assert lock["novec_peak_mw"] == read("utility-results.json")["novec_july_2027_mw"]
    assert read("calendar-results.json")["scheduled_2027"]["gas"]["units"] == 158


def test_sustainable_openings_invert_mature_use():
    d = read("pace-results.json")
    rates = d["sustained_openings_if_load_never_falls"]
    for row in rates.values():
        for size, share in [
            (row["gw_per_year_at_half_draw"], 0.5),
            (row["gw_per_year_at_80_pct"], 0.8),
            (30, row["draw_fraction_at_benchmark_gw"]),
        ]:
            assert annual_twh(size, share) == pytest.approx(row["annual_twh"], abs=0.004)
    assert rates["largest_four_year_average"]["gw_per_year_at_80_pct"] < 13
    assert sustainable_rate(210.24, 30)["gw_per_year_at_80_pct"] == 30
    with pytest.raises(ValueError):
        sustainable_rate(38, 0)
