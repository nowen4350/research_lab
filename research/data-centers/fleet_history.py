"""Replay the four-year planning calculation on prior EIA inventories. Exploratory."""

from argparse import ArgumentParser
from calendar import isleap
from math import fsum
from pathlib import Path

from ledger import report
from power_inputs import fleet_snapshot, national, panel
from supply import DELIVERY, delivered, flows, rounded, total

VINTAGES = range(2018, 2022)


def compare(vintage, fleet, history, generation):
    """Separate differences in installed capacity from utilization and calendar effects."""
    start, prior, end = (str(vintage + n) for n in (-2, -1, 4))
    plan = flows(
        {"observed_mw_and_cf": history, "net_summer_mw": fleet},
        factor=prior,
        base_year=start,
        plans=f"new_{end}",
        retire=f"retire_{end}",
    )
    realized = {}
    difference = {}
    same_groups = {}
    for tech, years in history.items():
        a, b = years[start], years[end]
        realized[tech] = delivered(b["summer_mw"] - a["summer_mw"], years[prior]["cf_pct"])
        difference[tech] = plan[tech]["net"] - realized[tech]
        same_groups[tech] = delivered(
            b["summer_mw"], b["cf_pct"], hours=8784 if isleap(int(end)) else 8760
        ) - delivered(a["summer_mw"], a["cf_pct"], hours=8784 if isleap(int(start)) else 8760)
    weighted = fsum(realized.values())
    reconstructed = fsum(same_groups.values())
    change = DELIVERY * (generation[end] - generation[start])
    return {
        "comparisons_twh": rounded(
            {
                "listed": total(plan),
                "no_further_changes": total(plan, "already_changed"),
                "reported_fleet_at_fixed_rates": weighted,
                "same_groups_at_reported_rates": reconstructed,
                "all_net_generation_after_allowance": change,
                "listed_minus_reported_fleet": total(plan) - weighted,
                "listed_minus_generation": total(plan) - change,
                "sum_of_absolute_fleet_differences": fsum(map(abs, difference.values())),
            }
        ),
        "listed_minus_reported_fleet_by_tech_twh": rounded(difference),
    }


def run(root):
    years = range(min(VINTAGES) - 2, max(VINTAGES) + 5)
    history = panel(root, years)
    generation = national(root, "us_gen.csv", "ELETPUS", years)
    results = {}
    for v in VINTAGES:
        fleet, audit = fleet_snapshot(root, v, "past-files.json")
        results[str(v)] = {"inventory": audit, **compare(v, fleet, history, generation)}
    return results


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--show", action="store_true")
    args = p.parse_args()
    report(run(args.root), "fleet-history.json", args.show)
