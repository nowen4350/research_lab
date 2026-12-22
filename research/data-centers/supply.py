"""US annual energy balance. Capacity changes are in average MW of net summer capability."""

from argparse import ArgumentParser
from math import fsum

from ledger import read, report

HOURS = 8760
DELIVERY = 0.95


def delivered(mw, factor_pct, delivery=DELIVERY, hours=HOURS):
    """Annual TWh at the load, allowing a signed change in average MW."""
    if not (0 <= factor_pct <= 100 and 0 < delivery <= 1 and hours > 0):
        raise ValueError("Invalid energy conversion")
    return mw * hours * factor_pct / 100 * delivery / 1e6


def flows(
    data,
    *,
    factor="2025",
    base_factor=None,
    base_year="2024",
    plans="new_2030",
    retire="retire_2030",
    cc_points=0,
    returns=False,
    delivery=DELIVERY,
    base_hours=HOURS,
):
    """Decompose effects at common dispatch unless a specific sensitivity changes it."""
    out = {}
    hist = data["observed_mw_and_cf"]
    if set(hist) != set(data["net_summer_mw"]) or not hist:
        raise ValueError("Technology coverage changed")
    for name, row in data["net_summer_mw"].items():
        ref = hist[name]
        cf = ref[factor]["cf_pct"] + (cc_points if name == "gas_cc" else 0)
        baseline = delivered(
            ref[base_year]["summer_mw"], ref[base_factor or factor]["cf_pct"], delivery, base_hours
        )
        available = row["operating"] + (row.get("return_2030", 0) if returns else 0)
        operating = delivered(available, cf, delivery) - baseline
        additions = delivered(row.get(plans, 0), cf, delivery)
        removals = delivered(row.get(retire, 0), cf, delivery)
        out[name] = dict(
            already_changed=operating,
            additions=additions,
            retirements=removals,
            net=operating + additions - removals,
        )
    return out


def total(flows, key="net"):
    return fsum(x[key] for x in flows.values())


def rounded(values):
    return {k: round(v, 3) for k, v in values.items()}


def scenario(data):
    flows_by_tech = flows(data)
    supply = total(flows_by_tech)
    demand = data["demand_twh"]
    inc = {k: v - demand["dc_2024"] for k, v in demand["dc_2030"].items()}
    reference = inc["reference"]
    enduse = data["us_end_use_twh"]
    other = enduse["2024"] - demand["dc_2024"]
    other_cases = {
        "flat": 0,
        "one_pct": other * (1.01**6 - 1),
        "conditional": demand["other_increment_conditional"],
    }
    margin = supply - reference
    alternatives = {
        "calendar_2030": {},
        "one_year_slip": {"plans": "late_2030"},
        "expected_returns_back_in_service": {"returns": True},
        "only_started": {"plans": "started_2030"},
        "no_further_builds": {"plans": None},
        "no_further_retirements": {"retire": None},
        "exit_2030_annualized": {"plans": "new", "retire": "retire"},
        "dispatch_2024_both": {"factor": "2024"},
        "actual_2024_factors_and_hours_to_2025_factors": {
            "base_factor": "2024",
            "base_hours": 8784,
        },
        "cc_five_points_higher_in_2030": {"cc_points": 5},
        "cc_five_points_lower_in_2030": {"cc_points": -5},
        "no_delivery_loss": {"delivery": 1.0},
    }
    output = {k: total(flows(data, **params)) for k, params in alternatives.items()}
    hist = data["observed_mw_and_cf"]
    eq_gw = {
        k: reference / delivered(1000, hist[k]["2025"]["cf_pct"])
        for k in ("nuclear", "gas_cc", "solar_pv", "wind")
    }
    gen = data["us_net_generation_twh"]
    check = {
        y: fsum(delivered(a[y]["summer_mw"], a[y]["cf_pct"], 1.0, hrs) for a in hist.values())
        for y, hrs in [("2024", 8784), ("2025", 8760)]
    }
    return {
        "dc_increase_twh": inc,
        "dc_average_growth_gw": rounded({k: v / 8.76 for k, v in inc.items()}),
        "equivalent_summer_gw_for_reference_alone": rounded(eq_gw),
        "interconnection_2030_gw_at_half_use": round(
            demand["dc_2030"]["reference"] / 8.76 / 0.5, 3
        ),
        "net_twh_by_technology": rounded({k: v["net"] for k, v in flows_by_tech.items()}),
        "net_summer_gw": rounded(
            {
                k: fsum(row.get(k, 0) for row in data["net_summer_mw"].values()) / 1000
                for k in ("operating", "new", "new_2030", "retire", "retire_2030")
            }
        ),
        "reference_supply_twh": rounded(
            {k: total(flows_by_tech, k) for k in next(iter(flows_by_tech.values()))}
        ),
        "supply_sensitivity_twh": rounded(output),
        "other_growth_twh": rounded(other_cases),
        "remaining_twh_by_dc_and_other": {
            k: rounded({case: supply - v - x for case, x in other_cases.items()})
            for k, v in inc.items()
        },
        "reference_margin_pct_of_planned_new_energy": round(
            100 * margin / total(flows_by_tech, "additions"), 3
        ),
        "total_us_energy_check": {
            "modeled_generation_twh": rounded(check),
            "pct_of_actual_net_generation": rounded(
                {y: 100 * v / gen[y] for y, v in check.items()}
            ),
            "end_use_increase_2019_to_2025_twh": round(enduse["2025"] - enduse["2019"], 3),
            "end_use_increase_to_sep_2026_yoy_twh": round(
                enduse["year_to_sep_2026"] - enduse["year_to_sep_2025"], 3
            ),
            "end_use_2025_increment_twh": round(enduse["2025"] - enduse["2024"], 3),
        },
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--show", action="store_true")
    report(scenario(read("power-inputs.json")), "supply-results.json", p.parse_args().show)
