"""Separate orders, production slots, scheduled commercial starts and meter delivery."""

from argparse import ArgumentParser
from calendar import monthrange
from math import ceil, fsum

from build_pace import timetable
from ledger import read, report
from ramp_output import loading
from supply import DELIVERY, HOURS


def rate(month, targets, ramp):
    """Annualized production ceiling in GW. Ramp each increment from the target year's start."""
    if not 1 <= ramp <= 12 or month < 0:
        raise ValueError("Invalid factory calendar")
    value = targets["2026"]
    for year, before in ((2028, 2026), (2030, 2028)):
        fraction = min(1, max(0, (month - 12 * (year - 2027) + 0.5) / ramp))
        value += fraction * (targets[str(year)] - targets[str(before)])
    return value


def label(month):
    year, m = divmod(month, 12)
    return f"{2027 + year}-{m + 1:02}"


def factory(order, targets, share, slot, lag, ramp, site_ready=0):
    """Optimistic continuous GW blocks. Month 0 is January 2027. No credit before service."""
    if order <= 0 or not 0 <= share <= 1 or min(slot, lag, site_ready) < 0:
        raise ValueError("Bad order or allocation")
    left = order
    batches = []
    for month in range(slot, 120):
        limit = share * rate(month, targets, ramp) / 12
        shipped = min(left, limit)
        if shipped > 0:
            batches.append((month, max(month + lag, site_ready), shipped))
            left -= shipped
        if left < 1e-9:
            break
    complete = left < 1e-9
    return {
        "first_possible_start": label(batches[0][1]) if batches else None,
        "shipment_complete": label(batches[-1][0]) if complete else None,
        "last_possible_start_if_no_delays": label(batches[-1][1]) if complete else None,
        "max_entered_gw_2027": round(fsum(n for _, start, n in batches if start < 12), 6),
    }


def manufacturing(inputs, evidence):
    ge = inputs["ge"]
    counts = evidence["ge"]
    targets = ge["annual_output_targets_gw"]
    lag = ge["example_delivery_to_commissioning_months"]
    slots = (0, (min(ge["slot_examples"]) - 2027) * 12)
    return {
        "ge_order_less_sales_gw": {
            k: round(counts[k]["orders_gw"] - counts[k]["sales_gw"], 2)
            for k in ("fy25", "9m26", "q3_26")
        },
        "q3_sales_annualized_gw": round(4 * counts["q3_26"]["sales_gw"], 2),
        "aeroderivatives_sold_9m26": counts["9m26"]["aeroderivatives_sold"],
        "years_at_constant_run_rate": {
            k: round(ge["equipment_and_reservations_q3_gw"] / v, 2) for k, v in targets.items()
        },
        "factory_gw_2028": {
            str(r): round(sum(rate(m, targets, r) for m in range(12, 24)) / 12, 3)
            for r in ge["factory_ramp_months"]
        },
        "illustrative_5gw_order": {
            f"first_{label(slot)}_share_{s:.0%}_ramp_{r}m": factory(5, targets, s, slot, lag, r)
            for slot in slots
            for s in (1, 0.1)
            for r in ge["factory_ramp_months"]
        },
    }


def visibility(entries):
    total = sum(v["kw"] for v in entries)
    prior = sum(v["visible_kw"].get(k, 0) for v in entries for k in ("both", "one_only"))
    if not total or any(v["kw"] != sum(v["visible_kw"].values()) for v in entries):
        raise ValueError("Visibility cohorts do not reconcile")
    return {
        "total_kw": total,
        "previous_november_kw": prior,
        "prior_pct": round(100 * prior / total, 2),
    }


def energy(monthly_kw, curve, delay):
    """Apply each month's age-specific loading to net summer kW, then convert kWh to TWh."""
    if len(monthly_kw) != 12 or len(curve) != 12 or delay < 0 or min(monthly_kw) < 0:
        raise ValueError("Expected a year of starts and loading data")
    return (
        DELIVERY
        / 1e9
        * fsum(
            kw * 24 * monthrange(2027, m + 1)[1] * curve[m - start] * (0.5 if m == start else 1)
            for i, kw in enumerate(monthly_kw)
            for start in [i + delay]
            for m in range(start, 12)
        )
    )


def scheduled(schedule, panels):
    all_gas = [sum(g["summer_kw"][m] for g in schedule.values()) for m in range(12)]
    old = read("calendar-results.json")
    if (
        sum(v["units"] for v in schedule.values()) != old["scheduled_2027"]["gas"]["units"]
        or all_gas != old["schedule_2027_summer_by_month"]["gas"]
    ):
        raise ValueError("Wrong US gas list")
    result = {
        "all_gas_midmonth_twh": {f"{u:.0%}": round(timetable(all_gas, 0.5, u), 3) for u in (0.6, 1)}
    }
    for lag in (0, 3, 6):
        part = {}
        for k in ("simple_cycle", "combined_cycle", "steam_section"):
            panel = panels["combined_cycle" if k == "steam_section" else k]["balanced_24"]["months"]
            curve = [loading(panel, i, i) for i in range(12)]
            part[k] = energy(schedule[k]["summer_kw"], curve, lag)
        part["turbines_and_steam"] = fsum(part.values())
        result[f"history_twh_delay_{lag}m"] = {k: round(v, 3) for k, v in part.items()}
    return result


def mobile(twh, unit_mw, fraction, hours):
    if unit_mw <= 0 or not 0 < fraction <= 1 or not 0 < hours <= HOURS:
        raise ValueError("Invalid mobile generator case")
    return ceil(max(0, twh) * 1e6 / (unit_mw * hours * fraction * DELIVERY))


def balance(annual, net_change, stable, openings_gw, unit_mw):
    """Flat other load, flat net imports, no extra resources. Other cases are linear shifts."""
    residual = annual["total"] - net_change["adjusted_after_5pct_loss"]
    annual_capacity = stable["summer_kw"] * HOURS / 1e9
    factors = {
        y: v["jan_oct_kwh"] / v["hours"] / stable["summer_kw"] for y, v in stable["by_year"].items()
    }
    best = max(factors, key=factors.get)
    increase = residual / DELIVERY / annual_capacity

    # Compare one common historical year, never each site's best month.
    def monthly(y, m):
        v = stable["by_year"][y]
        if sum(v["monthly_kwh"]) != v["jan_oct_kwh"]:
            raise ValueError("Month sum differs")
        return v["monthly_kwh"][m - 1] / (monthrange(int(y), m)[1] * 24 * stable["summer_kw"])

    changes = [monthly(best, m) - monthly("2026", m) for m in range(1, 11)]
    repeat = (factors[best] - factors["2026"]) * annual_capacity * DELIVERY
    higher = annual["total"] + annual["2027"] * (30 / openings_gw - 1)
    return {
        "data_centers_delivered_twh": annual["total"],
        "earlier_openings_twh": round(annual["total"] - annual["2027"], 3),
        "residual_delivered_twh": round(residual, 3),
        "residual_net_twh": round(residual / DELIVERY, 3),
        "mobile_units_for_residual": {
            "full_year_100pct": mobile(residual, unit_mw, 1, HOURS),
            "full_year_60pct": mobile(residual, unit_mw, 0.6, HOURS),
            "july_1_60pct": mobile(residual, unit_mw, 0.6, 184 * 24),
        },
        "new_summer_gw_at_60pct_all_year": {
            k: round(q * 1000 / (HOURS * DELIVERY * 0.6), 3)
            for k, q in (
                ("all_growth", annual["total"]),
                ("2027_openings", annual["2027"]),
                ("residual", max(0, residual)),
            )
        },
        "same_fleet_added_percentage_points": round(100 * increase, 3),
        "same_fleet_2026_jan_oct_plus_increment_pct": round(100 * (factors["2026"] + increase), 3),
        "best_jan_oct_year": best,
        "best_jan_oct_above_2026_pp": round(100 * (factors[best] - factors["2026"]), 3),
        "annualized_repeat_best_extra_delivered_twh": round(repeat, 3),
        "best_minus_2026_monthly_pp": [round(100 * c, 3) for c in changes],
        "months_covering_flat_increment": sum(c >= increase for c in changes),
        "margin_after_repeat_twh": round(repeat - residual, 3),
        "scale_to_30gw_same_timing": {
            "growth_twh": round(higher, 3),
            "margin_after_repeat_twh": round(
                net_change["adjusted_after_5pct_loss"] + repeat - higher, 3
            ),
        },
    }


def run():
    inputs = read("equipment-inputs.json")
    construction = read("construction-results.json")
    annual = construction["increment_twh_by_opening_year"]["12m_80%"]
    net = read("next-supply-results.json")["summary"]["change_2027_twh"]
    return {
        "factory": manufacturing(inputs, read("equipment-evidence.json")),
        "prior_actual": visibility(inputs["actual_starts"].values()),
        "prior_plan": visibility([inputs["planned_starts_2027"]]),
        "schedules": scheduled(inputs["gas_schedule_2027"], read("ramp-output.json")),
        "balance": balance(
            annual,
            net,
            read("dispatch.json"),
            construction["estimate"]["total_gw"],
            inputs["ge"]["california_mobile_unit_mw"],
        ),
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--show", action="store_true")
    report(run(), "power-gate.json", p.parse_args().show)
