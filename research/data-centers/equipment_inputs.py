"""Aggregate GPU sales estimates and US turbine plans from the pinned archives."""

import csv
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from functools import partial
from pathlib import Path

from build_inputs import page, quarters
from calendar_fleet import cohort, gas, kw, snapshot, starts, turbines
from ledger import archive, report


def chips(root):
    path = archive(root, "timelines_by_chip.csv", "sales-files.json")
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    check = quarters(rows)["counts"]
    selected = {}
    for r in rows:
        start = date.fromisoformat(r["Start date"])
        if r["Chip manufacturer"] != "Nvidia" or r["Incomplete"] or start.year != 2026:
            continue
        q = selected.setdefault(r["End date"], {"start": str(start), "models": {}})
        units, watts, cost, total = (
            int(r[k])
            for k in ("Number of Units", "Chip TDP (W)", "Chip Cost (USD)", "Cost Estimate (USD)")
        )
        if total != units * cost or cost <= 0 or str(start) != q["start"]:
            raise ValueError("Inconsistent chip estimate")
        q["models"][r["Chip type"]] = {"n": units, "w": watts, "price": cost}
    if sorted(selected) != ["2026-03-31", "2026-06-30", "2026-09-30"]:
        raise ValueError("Wrong complete sales periods")
    for end, q in selected.items():
        if sum(r["n"] for r in q["models"].values()) != check[end]["units"]:
            raise ValueError("Missing units")
    return selected


def visible(rows):
    """Require an unambiguous key across the full planned sheet. Any planned date counts."""
    counts = Counter(g.key for g in rows)
    return {g.key for g in rows if counts[g.key] == 1 and g.kw and turbines(g)}


def exposure(rows, one, two):
    if not rows or len({r.key for r in rows}) != len(rows):
        raise ValueError("Missing or ambiguous turbine cohort")
    by_age = Counter()
    for g in rows:
        label = "both" if g.key in one else "two_only"
        if g.key not in two:
            label = "one_only" if g.key in one else "neither"
        by_age[label] += g.kw
    return {
        "units": len(rows),
        "plants": len({g.plant for g in rows}),
        "kw": kw(rows),
        "visible_kw": dict(by_age),
    }


def schedule(rows):
    group = {
        "GT": "simple_cycle",
        "CT": "combined_cycle",
        "CS": "combined_cycle",
        "CA": "steam_section",
    }
    out = {}
    for g in rows:
        if not gas(g):
            continue
        if not g.summer_kw:
            raise ValueError("Missing net summer rating")
        name = group.get(g.mover, "other_gas")
        a = out.setdefault(name, {"summer_kw": [0] * 12, "nameplate_kw": 0, "units": 0})
        a["summer_kw"][g.month - 1] += g.summer_kw
        a["nameplate_kw"] += g.kw
        a["units"] += 1
    if not out:
        raise ValueError("Empty gas schedule")
    return out


def listing(root, year):
    nov = snapshot(root, "November", year, plans_only=year < 2021)
    return (
        visible(nov["Planned"]),
        [g for g in starts(nov["Operating"], year - 1) if turbines(g)] if year >= 2021 else [],
        cohort(nov["Planned"], 2027) if year == 2026 else [],
    )


def inventories(root):
    years = range(2018, 2027)
    with ProcessPoolExecutor(max_workers=3) as pool:
        obs = dict(zip(years, pool.map(partial(listing, root), years), strict=True))
    plans = obs[2026][2]
    entries = [g for g in plans if turbines(g)]
    if len(entries) != 120 or kw(entries) != 10273100:
        raise ValueError("Turbine list differs from November 2026")
    return {
        "actual_starts": {
            str(t): exposure(obs[t + 1][1], obs[t - 1][0], obs[t - 2][0]) for t in range(2020, 2026)
        },
        "planned_starts_2027": exposure(entries, obs[2025][0], obs[2024][0]),
        "gas_schedule_2027": schedule(plans),
    }


def supplier(root):
    """Check the example and factory language in the archived December 3 transcript."""
    q2 = page(root, "ge26q2.html", None, "equipment-files.json")
    q3 = page(root, "ge26q3.pdf", 1, "equipment-files.json")
    mobile = page(root, "tm2500.html", None, "equipment-files.json")
    if "four 30-MW" not in mobile or "120 total MW from four units" not in mobile:
        raise ValueError("Review TM2500 California example")
    if not all(
        x in q2 for x in ("20 GW of annual gas turbine output", "24 GW in 2028", "30 GW in 2030")
    ):
        raise ValueError("Review GE output targets")
    if "reservation agreements grew from 116 to 122 GW" not in q3:
        raise ValueError("Review GE reservations")
    text = [page(root, "ge-dec03.pdf", n, "outlook-files.json") for n in (4, 7)]
    if not all(s in text[0] for s in ("'30 and '31", "into '32", "6 to 12 months")) or not all(
        s in text[1] for s in ("2 years after they ship", "'27, commissioning in '29")
    ):
        raise ValueError("Review GE timing assumptions")
    return {
        "annual_output_targets_gw": {"2026": 20, "2028": 24, "2030": 30},
        "equipment_and_reservations_q3_gw": 122,
        "california_mobile_unit_mw": 30,
        "example_delivery_to_commissioning_months": 24,
        "factory_ramp_months": [6, 12],
        "slot_examples": [2030, 2031, 2032],
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--show", action="store_true")
    args = p.parse_args()
    report(
        {"epoch": chips(args.root), "ge": supplier(args.root), **inventories(args.root)},
        "equipment-inputs.json",
        args.show,
    )
