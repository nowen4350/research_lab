"""How much of a later set of reported starts was visible in earlier EIA plans?"""

import argparse
from collections import Counter
from pathlib import Path

from inventory import match, sheet_units
from ledger import report


def window(p, origin):
    return (origin, 12) < (p.year, p.month) <= (2026, 11) and 1 <= p.month <= 12


def compare(plans, latest, origin):
    """Use a common endpoint and two denominators. Only keys and reported fields."""
    keys = {p.key: p for p in plans}
    if len(keys) != len(plans) or not plans:
        raise ValueError("Duplicate or missing planned units")
    plants = {p.plant for p in plans}
    due = [p for p in plans if p.group != "storage" and window(p, origin) and p.kw]
    hits = list(match(due, latest["Operating"], latest["Planned"]))
    if not hits:
        raise ValueError("No scheduled units")
    new = [
        u
        for u in latest["Operating"]
        if u.status == "OP" and u.group != "storage" and u.kw and window(u, origin)
    ]
    if not new or len({u.key for u in new}) != len(new):
        raise ValueError("Missing or ambiguous operating units")
    stats = {g: Counter() for g in ("all", "gas", "wind", "solar", "other")}
    for x in hits:
        for g in ("all", x.plan.group):
            stats[g]["scheduled"] += x.plan.kw
            if x.online:
                stats[g]["confirmed_plan_size"] += x.plan.kw
    for u in new:
        p = keys.get(u.key)
        for g in ("all", u.group):
            s = stats[g]
            s["starts"] += u.kw
            if p is not None and p.fuel == u.fuel:
                s["listed"] += u.kw
                if window(p, origin) and p.kw:
                    s["listed_due"] += u.kw
            elif u.plant in plants:
                s["other_key_or_fuel"] += u.kw
            else:
                s["plant_absent_from_plans"] += u.kw
    out = {}
    for g, s in stats.items():
        if s["starts"] != s["listed"] + s["other_key_or_fuel"] + s["plant_absent_from_plans"]:
            raise ValueError("Non-exhaustive start categories")
        if s:
            out[g] = {k: v / 1000 for k, v in s.items()}
    return out


def run(root):
    last = sheet_units(root, 2026, plans=False)
    results = {"fixed_2026": {}, "since_vintage": {}}
    for year in range(2022, 2026):
        plans = sheet_units(root, year + 1, plans=True)["Planned"]
        results["since_vintage"][str(year)] = compare(plans, last, year)
        results["fixed_2026"][str(year)] = compare(plans, last, 2025)
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--show", action="store_true")
    args = p.parse_args()
    report(run(args.root), "pipeline-results.json", args.show)
