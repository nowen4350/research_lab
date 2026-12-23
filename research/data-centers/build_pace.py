"""Facility cohorts, an explicit startup calendar and all-customer energy benchmarks."""

import calendar
import json
from argparse import ArgumentParser
from math import fsum, isfinite

from ledger import read, report
from supply import DELIVERY, HOURS, delivered


def exposure(age, ramp_months):
    """Active fraction in year age, with openings uniform in year zero and linear ramp."""
    if not isinstance(age, int) or age < 0 or not isfinite(ramp_months) or ramp_months < 0:
        raise ValueError("Invalid cohort age or ramp")
    ramp = ramp_months / 12
    if age >= 1 + ramp:
        return 1.0

    def integral(t):
        # Double integral of min(t / ramp, 1), clamped to zero before opening.
        if t <= 0:
            return 0.0
        if t <= ramp:
            return t**3 / (6 * ramp)
        return t * t / 2 - t * ramp / 2 + ramp * ramp / 6

    # Integrate over both the opening date and the energy year.
    return integral(age + 1) - 2 * integral(age) + integral(age - 1)


def annual_twh(gw, share, pue=1):
    if not all(map(isfinite, (gw, share, pue))) or gw < 0 or not 0 <= share <= 1 or pue < 1:
        raise ValueError("Expected nonnegative GW, draw in [0,1] and PUE at least one")
    return gw * share * pue * HOURS / 1000


def cohorts(additions, profile, share, pue=1):
    """Energy from successive cohorts only. Each profile starts at age zero."""
    if not additions or len(profile) < len(additions) or any(not 0 <= v <= 1 for v in profile):
        raise ValueError("Need a complete operating profile")
    return [
        fsum(
            annual_twh(size, share, pue) * profile[t - c]
            for c, size in enumerate(additions[: t + 1])
        )
        for t in range(len(additions))
    ]


def changes(values):
    return [v - prev for v, prev in zip(values, [0, *values[:-1]], strict=True)]


def path(gw, share, profile, anchor, reference):
    rising = cohorts([gw] * 4, profile, share)
    delta = changes(rising)
    tail = rising[-1] - rising[0]
    return {
        "annual_increase_twh": [round(x, 4) for x in delta],
        "four_cohorts_2030_twh": round(rising[-1], 4),
        "fleet_2030_if_older_load_flat_after_anchor_twh": round(anchor + tail, 4),
        "mature_share_for_reference": round((reference - anchor) * share / tail, 6),
    }


def operating_hours(year, through, day_fraction):
    if not 1 <= through <= 12 or not 0 <= day_fraction <= 1:
        raise ValueError("Invalid start schedule")
    days = [calendar.monthrange(year, m)[1] for m in range(1, through + 1)]
    return [24 * (day_fraction * d + sum(days[m + 1 :])) for m, d in enumerate(days)] + [0] * (
        12 - through
    )


def timetable(monthly_kw, day_fraction, utilization=1, delivery=DELIVERY):
    """Net summer ratings held constant. day_fraction=0 starts at month's end."""
    if len(monthly_kw) != 12 or not 0 <= day_fraction <= 1 or any(x < 0 for x in monthly_kw):
        raise ValueError("Expected twelve nonnegative kW observations and fraction in [0,1]")
    hours = operating_hours(2027, 12, day_fraction)
    kwh = fsum(kw * length for kw, length in zip(monthly_kw, hours, strict=True))
    return delivered(kwh / HOURS / 1000, 100 * utilization, delivery)


def maximum_growth(usage, width):
    years = sorted(map(int, usage))
    if width < 1 or len(years) <= width or list(range(years[0], years[-1] + 1)) != years:
        raise ValueError("Expected consecutive annual observations")
    average, end = max(((usage[str(y)] - usage[str(y - width)]) / width, y) for y in years[width:])
    return {"from": end - width, "to": end, "annual_twh": round(average, 4)}


def date_sensitivity(plans):
    """Hold all ratings fixed and test alternative dates for three sites."""
    audit = plans["december_crosscheck"]
    monthly = plans["schedule_2027_summer_by_month"]["gas"].copy()
    monthly[11] -= audit["issuer_horizon_2028_summer"]
    shifted = timetable(monthly, 0.5)
    for index, kw in zip((4, 7), audit["yates_q2_and_q3_summer"], strict=True):
        monthly[11] -= kw
        monthly[index] += kw
    return {
        "remaining_nameplate_gw": (
            plans["scheduled_2027"]["gas"]["nameplate"] - audit["issuer_horizon_2028"]
        )
        / 1e6,
        "if_two_sites_defer_twh": round(shifted, 4),
        "also_move_yates_to_may_august_twh": round(timetable(monthly, 0.5), 4),
    }


def closing_fraction(ramp_months):
    """Fraction of mature demand on the last day, just after all openings."""
    if not isfinite(ramp_months) or ramp_months < 0:
        raise ValueError("Invalid ramp")
    years = ramp_months / 12
    return 1 - years / 2 if years <= 1 else 1 / (2 * years)


def sustainable_rate(twh, annual_gw):
    """Assume this much annual growth is available to the repeating cohorts alone."""
    if not isfinite(twh) or twh < 0 or annual_gw <= 0:
        raise ValueError("Need nonnegative TWh and positive annual additions")
    return {
        "annual_twh": twh,
        "gw_per_year_at_half_draw": round(twh / annual_twh(1, 0.5), 3),
        "gw_per_year_at_80_pct": round(twh / annual_twh(1, 0.8), 3),
        "draw_fraction_at_benchmark_gw": round(twh / annual_twh(annual_gw, 1), 6),
    }


def opening(gw, pue, budget, growth):
    """Test a single vintage against annual growth, without allocating any power."""
    mature = annual_twh(gw, 0.8, pue)
    first = mature * exposure(0, 12)
    return {
        "rating_gw": gw,
        "pue_multiplier": pue,
        "mature_annual_twh": round(mature, 4),
        "mature_average_gw": round(gw * pue * 0.8, 4),
        "twelve_month_ramp": {
            "opening_year_twh": round(first, 4),
            "closing_draw_gw": round(gw * pue * 0.8 * closing_fraction(12), 4),
            "older_dc_growth_to_match_two_thirds_twh": round(budget - first, 4),
            "all_other_growth_to_match_steo_twh": round(growth - first, 4),
        },
    }


def experiment(gw, prior, ramp, share, pue):
    profile = [exposure(t, ramp) for t in range(5)]
    total = cohorts([prior] + [gw] * 4, profile, share, pue)
    return {
        "new_capacity_gw_each_year": gw,
        "prior_year_openings_gw": prior,
        "months_to_mature": ramp,
        "mature_draw_fraction": share,
        "facility_to_it_multiplier": pue,
        "new_cohort_closing_draw_gw": round(gw * share * pue * closing_fraction(ramp), 4),
        "years": [2027, 2028, 2029, 2030],
        "annual_growth_twh_from_these_cohorts": [round(t, 4) for t in changes(total)[1:]],
        "eventual_annual_growth_twh_if_repeated": round(annual_twh(gw, share, pue), 4),
    }


def evaluate(inputs, plans, power):
    forecasts = inputs["steo"]
    growth = {
        key: {name: round(v[2] - v[1], 3) for name, v in rows.items()}
        for key, rows in forecasts.items()
        if key != "years"
    }
    disclosures = inputs["disclosures"]
    target = disclosures["rystad"]
    gw = target["new_gw_over"]
    usage = target["fleet_twh_approx"]
    reference = power["demand_twh"]["dc_2030"]["reference"]
    us = growth["all_customers_twh"]["consumption"]
    budget = us * 2 / 3
    mature = annual_twh(gw, 0.80)
    profiles = {str(m): [exposure(i, m) for i in range(4)] for m in (0, 6, 12, 24, 60)}
    twelve = profiles["12"]
    schedule = plans["schedule_2027_summer_by_month"]
    cc = power["observed_mw_and_cf"]["gas_cc"]["2025"]
    solar_wind = {
        k: power["observed_mw_and_cf"][tech]["2025"]["cf_pct"] / 100
        for k, tech in (("solar", "solar_pv"), ("wind", "wind"))
    }
    records = {str(w): maximum_growth(inputs["us_annual_end_use_twh"], w) for w in (1, 4)}
    thresholds = {
        "two_thirds_of_2027_growth": budget,
        "all_2027_growth": us,
        "largest_four_year_average": records["4"]["annual_twh"],
        "largest_annual_growth": records["1"]["annual_twh"],
    }
    return {
        "steo_growth": growth,
        "largest_end_use_increases_since_1990": records,
        "sustained_openings_if_load_never_falls": {
            k: sustainable_rate(v, gw) for k, v in thresholds.items()
        },
        "benchmark_gw": gw,
        "full_draw_full_year_twh": annual_twh(gw, 1),
        "annual_mature_at_80_pct_twh": mature,
        "if_both_forecasts_hold_twh": {
            "dc_growth": round(budget, 4),
            "implied_dc_2026": round(usage - budget, 4),
            "growth_from_earlier_rystad_base": usage - target["earlier_us_2026_twh_forecast"],
        },
        "openings_at_80_pct": {
            "benchmark_whole_site": opening(gw, 1, budget, us),
            "semianalysis_net_as_new_it": opening(
                disclosures["semianalysis"]["us_2027_net_it_gw_approx"], 1.2, budget, us
            ),
        },
        "linear_ramp_months_first_year_twh": {
            m: round(profile[0] * mature, 4) for m, profile in profiles.items()
        },
        "same_if_it_gw_pue_1_2_at_12_months_twh": round(annual_twh(gw, 0.8, 1.2) * twelve[0], 4),
        "dc_growth_with_prior_gw_at_12_months_twh": {
            str(prev): round(changes(cohorts([prev, gw], twelve, 0.8))[1], 4)
            for prev in (0, 5, 10, 20, 30)
        },
        "repeated_equal_openings": {
            "12_month_80_pct": path(gw, 0.8, twelve, usage, reference),
            "12_month_50_pct": path(gw, 0.5, twelve, usage, reference),
            "60_month_80_pct": path(gw, 0.8, profiles["60"], usage, reference),
            "20_points_per_calendar_year_75_pct": path(
                gw, 0.75, [0.2, 0.4, 0.6, 0.8], usage, reference
            ),
        },
        "all_scheduled_gas_at_summer_rating_2027_twh": {
            label: round(timetable(schedule["gas"], within), 4)
            for label, within in (("first_day", 1), ("midpoint", 0.5), ("month_end", 0))
        },
        "gas_date_sensitivity": date_sensitivity(plans),
        "midpoint_flows_2027_twh": {
            "gas_at_60_pct": round(timetable(schedule["gas"], 0.5, 0.6), 4),
            **{
                name + "_at_2025_cf": round(timetable(schedule[name], 0.5, value), 4)
                for name, value in solar_wind.items()
            },
        },
        "existing_cc_one_more_point_twh": round(delivered(cc["summer_mw"], 1), 4),
        "islanded_30gw_demand_gas_gw": [
            round(gw * (1 + extra / 100), 2) for extra in disclosures["iea"]["onsite_extra_pct"]
        ],
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--show", action="store_true")
    whatif = parser.add_subparsers(dest="action").add_parser("scenario")
    whatif.add_argument("--gw", type=float, default=30, help="annual additions from 2027 to 2030")
    whatif.add_argument("--prior", type=float, default=0, help="GW added in 2026")
    whatif.add_argument("--share", type=float, default=0.8, help="mature draw fraction")
    whatif.add_argument("--ramp", type=float, default=12, help="months from opening to mature load")
    whatif.add_argument("--pue", type=float, default=1, help="keep at 1 for whole-facility ratings")
    args = parser.parse_args()
    if args.action == "scenario":
        print(
            json.dumps(experiment(args.gw, args.prior, args.ramp, args.share, args.pue), indent=2)
        )
        raise SystemExit
    result = evaluate(
        read("outlook-inputs.json"), read("calendar-results.json"), read("power-inputs.json")
    )
    report(result, "pace-results.json", args.show)
