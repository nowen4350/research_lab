"""Compare project inventories, size a rack layout and account for sales vintages."""

import argparse
from calendar import monthrange
from datetime import date

from ledger import read, report

SHORT_TON = 0.90718474
CUBIC_YARD = 0.9144**3


def size(dgx, it_mw, share, pue, load):
    """Floor to whole racks within the compute budget. PUE applies to all IT once."""
    if not (0 < it_mw <= 1e6 and 0 <= share <= 1 and 1 <= pue <= 10 and 0 <= load <= 1):
        raise ValueError("Check IT MW, share, PUE and average draw fraction")
    racks = int(it_mw * 1000 * share / dgx["approx_rack_kw"])
    count = racks * dgx["trays"] * dgx["gpus_per_tray"]
    return dict(
        it_mw=it_mw,
        compute_rack_share=share,
        racks=racks,
        gpus=count,
        pue=pue,
        average_it_fraction=load,
        full_facility_mw=round(it_mw * pue, 4),
        average_facility_mw=round(it_mw * pue * load, 4),
        facility_twh=round(it_mw * pue * load * 8760 / 1e6, 6),
    )


def exposure(counts, lag_days):
    """Fixed lag after estimated sale, uniform within each calendar quarter, one-year flow."""
    start = date(2025, 9, 30)
    finish = date(2026, 9, 30)
    if not 0 <= lag_days <= (finish - start).days:
        raise ValueError("Lag outside last-year cohort")
    previous = start
    units = tdp = 0
    waiting = 0.0
    for day in ("2025-12-31", "2026-03-31", "2026-06-30", "2026-09-30"):
        end = date.fromisoformat(day)
        overlap = min((end - previous).days, max(0, lag_days - (finish - end).days))
        units += counts[day]["units"]
        tdp += counts[day]["tdp_w"]
        waiting += counts[day]["units"] * overlap / (end - previous).days
        previous = end
    return {
        "lag_days": lag_days,
        "units": units,
        "tdp_gw": round(tdp / 1e9, 6),
        "in_transit_or_not_yet_active": round(waiting),
        "pct_of_year": round(100 * waiting / units, 3),
    }


def service_window(cohort, evidence):
    """Bounds in calendar dates for full-cluster service. Receipt is only a latest date."""
    if cohort["reported_live"] != evidence["b200s_in_training_run"]:
        raise ValueError("Training and live counts differ")
    target = date.fromisoformat(evidence["target_quarter_ended"])
    received_by = date.fromisoformat(cohort["received_by"])
    first = date.fromisoformat(evidence["service_month"] + "-01")
    last = min(
        first.replace(day=monthrange(first.year, first.month)[1]),
        date.fromisoformat(cohort["announced_live_by"]),
    )
    if last < first:
        raise ValueError("Announced before the reported month of service")
    return {
        "min_calendar_days_from_receipt": max(0, (first - received_by).days),
        "calendar_days_after_target": [(day - target).days for day in (first, last)],
    }


def study(data, manual):
    cases = data["cases"]
    model = cases["dgx"]
    counts = data["sales_estimates"]["counts"]
    cb = cases["cb4"]
    fr = cases["data4"]
    scale = 100 / cb["it_mw"]
    company = manual["abilene"]
    oracle_density = company["gb200_units"] / company["it_mw"]
    ireland = cases["ireland_metered_gwh"]
    year = ireland["2025"]
    prev = ireland["2024"]
    global_case = manual["sp_2025"]["global_scenario_2026_mt"]
    return {
        "e2e_first_cluster": service_window(
            cases["e2e_first_cluster"], manual["e2e_first_cluster"]
        ),
        "sales_2022q1_to_2026q3": sum(q["units"] for q in counts.values()),
        "sales_year_to_sep_2026": [exposure(counts, d) for d in (0, 14, 30, 90, 180)],
        "example": size(model, 100, 0.85, 1.2, 0.7),
        "at_full_draw": size(model, 100, 0.85, 1.2, 1),
        "gb200_per_100mw_reported_density": round(oracle_density * 100),
        "b200_per_mw_reported_approx": cases["hive_delayed_b200"] / cases["hive_load_it_mw"],
        "cb4_per_100_it_mw": {
            "steel_t_above_if_short_tons": round(cb["steel_over_tons"] * SHORT_TON * scale, 2),
            "steel_t_above_if_metric": round(cb["steel_over_tons"] * scale, 2),
            "concrete_nearly_m3": round(cb["concrete_nearly_yd3"] * CUBIC_YARD * scale, 2),
            "cable_miles": round(cb["cable_miles"] * scale, 2),
            "conduit_miles": round(cb["conduit_miles"] * scale, 2),
        },
        "data4_per_100_it_mw": {
            "steel_t": 100 * fr["steel_metric_t"] / fr["it_mw"],
            "concrete_m3": 100 * fr["concrete_m3"] / fr["it_mw"],
        },
        "copper_t_per_100_installed_mw": [
            100 * x for x in manual["sp_2026"]["non_crypto_copper_t_per_mw"]
        ],
        "global_2026_scenario_mt": global_case,
        "pct_of_2025_world_refined_copper_for_scale": round(
            100 * global_case["copper"] / manual["usgs"]["world_refined_copper_2025_mt"], 2
        ),
        "ireland_2025": {
            "meter_share_pct": round(100 * year["centers"] / year["all"], 2),
            "increment_gwh": year["centers"] - prev["centers"],
            "share_of_metered_increase_pct": round(
                100 * (year["centers"] - prev["centers"]) / (year["all"] - prev["all"]), 2
            ),
        },
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--show", action="store_true")
    sub = p.add_subparsers(dest="cmd")
    example = sub.add_parser("size", help="Run a hypothetical IT-load scenario")
    example.add_argument("it_mw", type=float)
    example.add_argument("--share", type=float, default=0.85)
    example.add_argument("--pue", type=float, default=1.20)
    example.add_argument("--load", type=float, default=0.70)
    args = p.parse_args()
    inputs = read("build-inputs.json")
    if args.cmd == "size":
        result = size(inputs["cases"]["dgx"], args.it_mw, args.share, args.pue, args.load)
        report(result, "", True)
    else:
        report(study(inputs, read("references.json")), "build-results.json", args.show)
