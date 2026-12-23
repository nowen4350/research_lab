"""Next-year plant starts. Match November plans to the following December’s inventory."""

import re
from argparse import ArgumentParser
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from inventory import Unit, match
from ledger import archive, read, report
from openpyxl import load_workbook
from power_inputs import values

MANIFESTS = ("calendar-files.json", "grid-files.json", "past-files.json")
YEARS = tuple(range(2019, 2026))


@dataclass(frozen=True)
class Generator(Unit):
    mover: str
    summer_kw: int
    area: str
    site: str = ""


def capacity(row, field):
    value = Decimal(values(row, field + " Capacity (MW)") or "0") * 1000
    if value != int(value) or value < 0:
        raise ValueError("Invalid kW")
    return int(value)


def generators(sheet, title):
    """Include the steam section, engine type, summer rating and operator area."""
    it = sheet.iter_rows(values_only=True)
    if title not in str(next(it)[0]):
        raise ValueError(f"Wrong generator vintage, expected {title}")
    fields = next(it)
    if "Plant ID" not in fields:  # Older sheets have no spacer.
        fields = next(it)
    fields = [" ".join(str(x).split()) for x in fields]
    prefix = "Planned Operation" if sheet.title == "Planned" else "Operating"
    for line in it:
        row = dict(zip(fields, line, strict=True))
        if row["Plant ID"] is None and row["Generator ID"] is None:
            continue
        status = re.match(r"\(([A-Z]+)\)", values(row, "Status"))
        code = row["Generator ID"]
        if not row["Plant ID"] or code is None or not str(code).strip() or not status:
            raise ValueError("Missing generator key or status")
        yield Generator(
            int(row["Plant ID"]),
            str(code).strip(),
            capacity(row, "Nameplate"),
            values(row, "Energy Source Code"),
            values(row, "Technology"),
            status[1],
            int(values(row, prefix + " Year") or 0),
            int(values(row, prefix + " Month") or 0),
            values(row, "Prime Mover Code"),
            capacity(row, "Net Summer"),
            values(row, "Balancing Authority Code"),
            values(row, "Plant Name"),
        )


def snapshot(root, month, year, *, plans_only=False):
    name = f"{month.lower()}_generator{year}.xlsx"
    (manifest,) = [m for m in MANIFESTS if name in read(m)]
    book = load_workbook(archive(root, name, manifest), read_only=True, data_only=True)
    try:
        tables = ("Planned",) if plans_only else ("Planned", "Operating")
        data = {tab: list(generators(book[tab], f"{month} {year}")) for tab in tables}
        if not all(data.values()):
            raise ValueError("Empty generator sheet")
        return data
    finally:
        book.close()


def cohort(rows, year):
    plans = [r for r in rows if r.kw and r.year == year and 1 <= r.month <= 12]
    if not plans or len(plans) != len({p.key for p in plans}):
        raise ValueError("Missing or ambiguous plans")
    return plans


def starts(rows, year, through=12):
    return [
        r for r in rows if r.status == "OP" and r.year == year and 1 <= r.month <= through and r.kw
    ]


def collect(root):
    """Each November serves as a new plan and a check on the previous year's dates."""
    plans = {}
    first = {}
    results = {}
    december = []
    for year in range(YEARS[0] - 1, 2027):
        nov = snapshot(root, "November", year, plans_only=year - 1 not in YEARS)
        if year - 1 in YEARS:
            target = year - 1
            late = observe(plans.pop(target), nov, target)
            december.extend(o for o in late[0] if gas(o.plan) and o.plan.month == 12)
            results[str(target)] = compare(first.pop(target), late, target)
        if year + 1 in YEARS:
            plans[year + 1] = cohort(nov["Planned"], year + 1)
        if year in YEARS:
            dec = snapshot(root, "December", year)
            first[year] = observe(plans[year], dec, year)
    data = materialize(
        results, cohort(nov["Planned"], 2027), starts(nov["Operating"], 2026, 11), december
    )
    data["operating_2026_gas_kw_by_start_year"] = {
        str(y): kw(p for p in starts(nov["Operating"], y) if gas(p))
        for y in (2001, 2002, 2003, 2023, 2024, 2025)
    }
    return data


def observe(plans, snapshot, year):
    return list(match(plans, snapshot["Operating"], snapshot["Planned"])), starts(
        snapshot["Operating"], year
    )


def generation(unit):
    return unit.group != "storage"


def gas(unit):
    return unit.group == "gas"


def turbines(unit):
    return gas(unit) and unit.mover in ("GT", "CT", "CS")


def begun(unit):
    return unit.stage != "earlier_or_other"


def commissioning(outcomes, year):
    return [o for o in outcomes if o.online and o.actual.year == year and 1 <= o.actual.month <= 12]


def kw(units):
    return sum(r.kw for r in units)


def split(rows):
    return {
        "begun": kw(r for r in rows if begun(r)),
        "earlier": kw(r for r in rows if not begun(r)),
    }


def comparison(first, late, year, eligible):
    planned = [o.plan for o in first[0] if eligible(o.plan)]
    initial = [o.plan for o in commissioning(first[0], year) if eligible(o.plan)]
    later = [o for o in commissioning(late[0], year) if eligible(o.plan)]
    winners = [o.plan for o in later]
    gross = [u for u in late[1] if eligible(u)]
    return {
        "scheduled": split(planned),
        "first_match": kw(initial),
        "revised_match": split(winners),
        "first_gross": kw(u for u in first[1] if eligible(u)),
        "revised_gross": kw(gross),
        "revised_match_actual_size": kw(o.actual for o in later),
        "by_original_month": kw(o.plan for o in later if o.in_month),
        "december_plan": kw(p for p in planned if p.month == 12),
        "december_match": kw(p for p in winners if p.month == 12),
    }


def december_gas(outcomes):
    """Track each December target into the later filing and bound single-plant influence."""
    by_year = Counter()
    by_key = Counter()
    weights = Counter()
    winners = Counter()
    destinations = Counter()
    for o in outcomes:
        if not gas(o.plan) or o.plan.month != 12:
            continue
        year = o.plan.year
        by_year[year, o.plan.plant] += o.plan.kw
        by_key[o.plan.key] += 1
        weights[o.plan.plant] += o.plan.kw
        label = o.category
        if o.online:
            if not 1 <= o.actual.month <= 12 or o.actual.year <= 0:
                label = "unknown_date"
            elif o.actual.year == year:
                label = "in_year"
                winners[o.plan.plant] += o.plan.kw
            else:
                label = "later" if o.actual.year > year else "earlier"
        destinations[label] += o.plan.kw
    return {
        "plant_years": len(by_year),
        "plants": len(weights),
        "unique_keys": len(by_key),
        "rows": by_key.total(),
        "largest_plant_year": max(by_year.values(), default=0),
        "scheduled": weights.total(),
        "matched": winners.total(),
        "largest": max(weights.values(), default=0),
        "largest_hit": max(winners.values(), default=0),
        "destinations": dict(destinations),
    }


def compare(first, late, year):
    if (
        not first[1]
        or not late[1]
        or not first[0]
        or [o.plan for o in first[0]] != [o.plan for o in late[0]]
    ):
        raise ValueError("Calendar data incomplete or inconsistent")
    return {
        name: comparison(first, late, year, test)
        for name, test in (("generation", generation), ("gas", gas), ("turbine_units", turbines))
    }


def describe(rows):
    return {
        "units": len(rows),
        "plants": len({p.plant for p in rows}),
        "nameplate": kw(rows),
        "summer": sum(p.summer_kw for p in rows),
        **split(rows),
        "december": kw(p for p in rows if p.month == 12),
        "fourth_quarter": kw(p for p in rows if p.month >= 10),
    }


def profile(rows):
    return {
        "generation": describe([p for p in rows if generation(p)]),
        "turbine_units": describe([p for p in rows if turbines(p)]),
        **{
            label: describe([p for p in rows if p.group == label])
            for label in ("gas", "solar", "wind", "other", "storage")
        },
    }


def schedule(rows):
    """Monthly potential under a common 365-day calendar, net summer kW."""
    return {
        name: [
            sum(p.summer_kw for p in rows if p.group == name and p.month == m) for m in range(1, 13)
        ]
        for name in ("gas", "solar", "wind", "other")
    }


def december_profile(rows):
    weights = Counter()
    for p in rows:
        weights[p.plant] += p.kw
    return {
        **describe(rows),
        "largest": max(weights.values(), default=0),
        "approvals_not_initiated": kw(p for p in rows if p.status == "P"),
    }


def crosscheck(plans):
    """Flag discrepancies with named public reports without changing any EIA dates."""
    rows = [p for p in plans if gas(p) and p.month == 12]
    sizes = Counter()
    for p in rows:
        sizes[p.site] += p.kw
    # Review all projects with at least 200 MW due in December. See turbines.md.
    reviewed = {
        "Kingston",
        "Mohave Energy Park",
        "Hallsville",
        "Yates",
        "Project Matador Gas Plant (PMG)",
        "R M Schahfer",
        "Fort St Vrain",
    }
    if {site for site, rating in sizes.items() if rating >= 200_000} != reviewed or len(
        sizes
    ) != len({p.plant for p in rows}):
        raise ValueError("Revisit site identities or audit scope")
    # The issuer discusses the whole site. Parts could enter service sooner.
    later = [p for p in rows if p.site in {"Kingston", "Mohave Energy Park"}]
    yates = {p.code: p.summer_kw for p in rows if p.site == "Yates"}
    if set(yates) != {"9", "10"}:
        raise ValueError("Yates units changed")
    return {
        "reviewed_sites": len(reviewed),
        "reviewed": kw(p for p in rows if p.site in reviewed),
        "issuer_horizon_2028": kw(later),
        "issuer_horizon_2028_summer": sum(p.summer_kw for p in later),
        "yates_q2_and_q3_summer": [yates["9"], yates["10"]],
        "headline_2027": kw(p for p in rows if p.site in {"Yates", "Hallsville"}),
        "p_with_project_progress": kw(
            p for p in rows if p.site in {"Yates", "Hallsville", "Kingston"} and p.status == "P"
        ),
    }


def materialize(results, plans, op, december):
    if (
        sorted(map(int, results)) != list(YEARS)
        or not plans
        or not op
        or any(not p.summer_kw for p in plans)
    ):
        raise ValueError("Missing year, capacity, or starts")
    return {
        "unit": "kW unless counts",
        "completed_years": results,
        "december_gas_history": december_gas(december),
        "scheduled_2027": profile(plans),
        "december_2027_gas": december_profile([p for p in plans if gas(p) and p.month == 12]),
        "december_crosscheck": crosscheck(plans),
        "gas_by_prime_mover": {
            k: describe([p for p in plans if gas(p) and p.mover == k])
            for k in sorted({p.mover for p in plans if gas(p)})
        },
        "schedule_2027_summer_by_month": schedule(plans),
        "operating_starts_2026_to_november": {
            k: row["nameplate"] for k, row in profile(op).items()
        },
        "pjm_area_2027": {
            k: row["nameplate"] for k, row in profile([p for p in plans if p.area == "PJM"]).items()
        },
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--show", action="store_true")
    args = parser.parse_args()
    report(collect(args.root), "calendar-results.json", args.show)
