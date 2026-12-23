"""Next-year US generation change implied by fleet changes at past capacity factors. Exploratory."""

from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from math import fsum
from pathlib import Path

from calendar_fleet import MANIFESTS
from ledger import archive, read, report
from openpyxl import load_workbook
from power_inputs import TECH, fraction, national, panel, units, values
from supply import delivered, rounded

YEARS = range(2019, 2026)
TARGET = 2027
PARTS = ("carryover", "additions", "retirements")


def share(start, end, year):
    """Fraction of a year between the months after entry and exit. None means no exit."""
    begun = fraction(*start, target=year)
    return max(0, begun - (fraction(*end, target=year) if end else 0))


def when(record, prefix, *, floor=None):
    """Read a date. An event still pending cannot precede the inventory, so use its floor."""
    year = int(values(record, prefix + " Year") or 0)
    if not year:
        return None
    date = year, int(values(record, prefix + " Month") or 6)
    return max(date, floor) if floor else date


def change(records, vintage, target, *, cut=None):
    """Average MW in target minus the preceding year, split at the planning month.

    Carryover covers events through the cut. Later entries and exits are separate.
    """
    cut = cut or (target - 1, 11)
    pending = vintage, 12
    out = {part: Counter() for part in PARTS}
    seen = set()
    reversed_mw = 0
    for sheet, record in records:
        tech = TECH.get(values(record, "Technology"))
        mw = float(values(record, "Net Summer Capacity (MW)") or 0)
        if not tech or not mw:
            continue
        if sheet == "Operating" and not values(record, "Status").startswith("(OP)"):
            continue
        if sheet == "Planned":
            start, end = when(record, "Planned Operation", floor=pending), None
        else:
            start = when(record, "Operating")
            end = (
                when(record, "Retirement")
                if sheet == "Retired"
                else when(record, "Planned Retirement", floor=pending)
            )
        if sheet == "Planned" and not start:
            continue  # Two early lists each have under 3 MW of undated plans.
        if not start or (sheet == "Retired" and not end):
            raise ValueError("Missing event date")
        if start[0] > target or (end and end[0] < target - 1):
            continue
        key = values(record, "Plant ID"), values(record, "Generator ID"), sheet == "Retired"
        if not all(key[:2]) or key in seen or mw < 0:
            raise ValueError("Ambiguous or invalid generator")
        seen.add(key)

        if end and end < start:
            # One 70.9 MW retired wind record says it closed before it opened.
            reversed_mw += mw
            continue

        def step(event):
            return fraction(*event, target=target) - fraction(*event, target=target - 1)

        entered = mw * step(start)
        left = mw * step(end) if end else 0
        out["additions" if start > cut else "carryover"][tech] += entered
        if end and end > cut:
            out["retirements"][tech] += left
        else:
            out["carryover"][tech] -= left
    if reversed_mw > 100:
        raise ValueError("Too much capacity exits before it enters")
    if not seen or not out["carryover"]:
        raise ValueError("No units in scope")
    return out


def energy(changes, factors):
    """Net generation TWh at fixed rates and 365 days. No delivery loss is taken."""
    return {
        part: fsum(delivered(mw, factors[t], delivery=1) for t, mw in row.items())
        for part, row in changes.items()
    }


def net(parts, add=1, retire=1):
    return parts["carryover"] + add * parts["additions"] - retire * parts["retirements"]


def realization(rows, before):
    """Pooled later-to-listed ratios using only years complete at the planning date."""
    past = [r for y, r in rows.items() if int(y) < before]
    if not past:
        return None
    return {
        part: fsum(r["later"][part] for r in past) / fsum(r["listed"][part] for r in past)
        for part in PARTS[1:]
    }


def adjusted(parts, ratio):
    return net(parts, ratio["additions"], ratio["retirements"])


def errors(pairs):
    diffs = [a - b for a, b in pairs]
    if not diffs:
        raise ValueError("No comparisons")
    return {
        "mean_absolute": fsum(map(abs, diffs)) / len(diffs),
        "mean": fsum(diffs) / len(diffs),
        "lowest": min(diffs),
        "highest": max(diffs),
    }


def summarize(rows, generation, plan):
    """Score listed and adjusted fleets against change per 365 days and simple baselines."""
    days = {int(y): 366 if int(y) % 4 == 0 else 365 for y in generation if y.isdigit()}
    normal = {y: generation[str(y)] * 365 / n for y, n in days.items()}
    delta = {y: normal[y] - normal[y - 1] for y in normal if y - 1 in normal}
    table = {}
    for key, row in rows.items():
        y = int(key)
        ratio = realization(rows, y - 1)
        table[key] = {
            "listed": net(row["listed"]),
            "later_fleet": net(row["later"]),
            "no_change": 0.0,
            "prior_five_mean": fsum(delta[k] for k in range(y - 6, y - 1)) / 5,
            "observed": delta[y],
            "observed_actual_days": generation[key] - generation[str(y - 1)],
        }
        if ratio:
            table[key]["adjusted"] = adjusted(row["listed"], ratio)

    def score(name, against="observed", keys=table):
        return rounded(errors([(table[k][name], table[k][against]) for k in keys]))

    later = [k for k in table if "adjusted" in table[k]]
    simple = ("listed", "no_change", "prior_five_mean")
    ratio = realization(rows, TARGET - 1)
    central = adjusted(plan["listed"], ratio)
    by_year = [
        adjusted(plan["listed"], {p: r["later"][p] / r["listed"][p] for p in PARTS[1:]})
        for r in rows.values()
    ]
    span = score("adjusted", keys=later)
    recent = fsum(delta[y] for y in range(TARGET - 6, TARGET - 1)) / 5
    return {
        "annual_twh": {k: rounded(v) for k, v in table.items()},
        "error_twh_all_years": {
            **{k: score(k) for k in (*simple, "later_fleet")},
            "listed_minus_later_fleet": score("listed", "later_fleet"),
        },
        "error_twh_from_2021": {
            **{k: score(k, keys=later) for k in (*simple, "adjusted", "later_fleet")},
            "adjusted_minus_later_fleet": score("adjusted", "later_fleet", later),
            "listed_minus_later_fleet": score("listed", "later_fleet", later),
        },
        "change_2027_twh": rounded(
            {
                "listed": net(plan["listed"]),
                "adjusted": central,
                "lowest_single_year_ratios": min(by_year),
                "highest_single_year_ratios": max(by_year),
                "no_further_changes": plan["listed"]["carryover"],
                "adjusted_less_highest_past_error": central - span["highest"],
                "adjusted_less_lowest_past_error": central - span["lowest"],
                "prior_five_mean": recent,
                "listed_after_5pct_loss": 0.95 * net(plan["listed"]),
                "adjusted_after_5pct_loss": 0.95 * central,
            }
        ),
        "realization_2019_to_2025": rounded(ratio),
        "generation_year_to_sep_2026_twh": round(generation["year_to_sep_2026"], 3),
        "illustrative_level_twh": round(generation["year_to_sep_2026"] + central, 3),
        "growth_year_to_sep_2026_twh": round(
            generation["year_to_sep_2026"] - generation["year_to_sep_2025"], 3
        ),
    }


def inventory(root, vintage):
    name = f"november_generator{vintage}.xlsx"
    (manifest,) = [m for m in MANIFESTS if name in read(m)]
    book = load_workbook(archive(root, name, manifest), read_only=True, data_only=True)
    try:
        return [
            (tab, r)
            for tab in ("Operating", "Planned", "Retired")
            for r in units(book[tab], vintage)
        ]
    finally:
        book.close()


def snapshot(root, vintage):
    """Read one inventory for next year's plan and for the previous year's outcome."""
    data = inventory(root, vintage)
    listed = later = None
    if vintage + 1 in (*YEARS, TARGET):
        listed = change(data, vintage, vintage + 1)
    if vintage - 1 in YEARS:
        actual = [(tab, r) for tab, r in data if tab != "Planned"]
        later = change(actual, vintage, vintage - 1)
    return listed, later


def collect(root):
    history = panel(root, range(YEARS[0] - 2, TARGET - 1))
    generation = national(root, "us_gen.csv", "ELETPUS", range(YEARS[0] - 7, TARGET - 1))
    vintages = range(YEARS[0] - 1, TARGET)
    with ProcessPoolExecutor(max_workers=4) as pool:
        snapshots = dict(zip(vintages, pool.map(partial(snapshot, root), vintages), strict=True))
    listed = {v + 1: pair[0] for v, pair in snapshots.items()}
    later = {v - 1: pair[1] for v, pair in snapshots.items()}

    def factors(year):
        # The last complete calendar year available at the November planning date.
        return {t: x[str(year - 2)]["cf_pct"] for t, x in history.items()}

    rows = {
        str(y): {
            "listed": rounded(energy(listed[y], factors(y))),
            "later": rounded(energy(later[y], factors(y))),
        }
        for y in YEARS
    }
    plan = listed[TARGET]
    cf = factors(TARGET)
    return {
        "years": rows,
        "plan_2027": {
            "listed": rounded(energy(plan, cf)),
            "average_mw_change": {k: round(fsum(v.values()), 3) for k, v in plan.items()},
            "listed_net_by_technology_twh": rounded(
                {t: net(energy({p: {t: plan[p][t]} for p in PARTS}, cf)) for t in sorted(cf)}
            ),
        },
        "generation_twh": generation,
    }


def result(data):
    return {
        **data,
        "summary": summarize(data["years"], data["generation_twh"], data["plan_2027"]),
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path, nargs="?", help="omit to rescore the saved aggregates")
    p.add_argument("--show", action="store_true")
    args = p.parse_args()
    name = "next-supply-results.json"
    if args.root:
        data = collect(args.root)
    else:
        data = {k: v for k, v in read(name).items() if k != "summary"}
    report(result(data), name, args.show)
