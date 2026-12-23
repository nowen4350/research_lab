"""How hard have the same US combined-cycle sites run in comparable calendar windows?"""

from argparse import ArgumentParser
from calendar import monthrange
from pathlib import Path

from ledger import report
from next_supply import inventory as plan_records
from opening_output import unchanged
from power_inputs import values
from ramp_output import openings, panel

SPAN = tuple(range(2022, 2027))


def eligible(pid, inventory, output, years):
    units = inventory[years[-1]][pid]
    movers = {g.mover for g in units}
    if not (
        movers <= {"CT", "CS", "CA"} and movers & {"CT", "CS"} and all(g.summer_kw for g in units)
    ):
        return False
    for y in years:
        record = output[y].get(pid)
        if not record or (y < 2026 and record.frequency != {"M"}):
            return False
        if not all(y * 12 + i in record.months for i in range(10)):
            return False
    return True


def changing_sites(records):
    """Drop a site if its gas fleet is slated to change by December 2027."""
    sites = set()
    for sheet, row in records:
        if values(row, "Energy Source Code") != "NG" or sheet == "Retired":
            continue
        label = "Planned Retirement Year" if sheet == "Operating" else "Planned Operation Year"
        year = int(values(row, label) or 0)
        if 0 < year <= 2027:
            sites.add(int(values(row, "Plant ID")))
    return sites


def common(inventory, output, exclude, years=SPAN):
    # Adjacent triples enforce the same OP identifiers, mover, ratings and start dates.
    stable = set.intersection(
        *(unchanged([inventory[y - 1], inventory[y], inventory[y + 1]], y) for y in years[1:-1])
    ) - {99999}
    candidate = {pid for pid in stable if eligible(pid, inventory, output, years)}
    sites = candidate - exclude
    if not sites:
        raise ValueError("No comparable plants")
    size = sum(g.summer_kw for pid in sites for g in inventory[years[-1]][pid])
    totals = {}
    for year in years:
        net = [sum(output[year][p].months[year * 12 + i] for p in sites) for i in range(10)]
        hours = 24 * sum(monthrange(year, m)[1] for m in range(1, 11))
        totals[str(year)] = {
            "jan_oct_kwh": sum(net),
            "hours": hours,
            "monthly_kwh": net,
            "loading_pct": round(100 * sum(net) / size / hours, 3),
        }
    return {
        "sites": len(sites),
        "excluded_planned_change": len(candidate - sites),
        "summer_kw": size,
        "by_year": totals,
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--show", action="store_true")
    args = p.parse_args()
    data = panel(args.root)
    report(openings(*data), "ramp-output.json", False)
    report(common(*data, changing_sites(plan_records(args.root, 2026))), "dispatch.json", args.show)
