"""How much gas generation came from new and unchanged US plants?"""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from dataclasses import replace
from io import BytesIO
from math import isfinite
from pathlib import Path
from zipfile import ZipFile

from build_pace import operating_hours
from calendar_fleet import YEARS, gas, kw, snapshot, starts, turbines
from ledger import archive, read, report
from openpyxl import load_workbook


def records(sheet, names):
    """Match the header by label. Preliminary and annual files differ by one row."""
    rows = sheet.iter_rows(values_only=True)
    for _ in range(8):
        fields = [" ".join(str(v).split()) for v in next(rows)]
        if fields[0] == "Plant Id":
            columns = [fields.index(name) for name in names]
            for row in rows:
                if row[0] is not None:
                    yield tuple(row[i] for i in columns)
            return
    raise ValueError("Missing EIA-923 headings")


def kwh(value, year, target):
    if year != target or not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError("Missing net MWh or wrong reporting year")
    return round(1_000 * value)


def production(root, year):
    """Plant totals by fuel on page 1. Page 4 covers selected generators, all fuels."""
    path = archive(root, f"f923_{year}.zip", "output-files.json")
    with ZipFile(path) as z:
        (name,) = [n for n in z.namelist() if "Schedules_2_3_4_5" in n and n.endswith(".xlsx")]
        if ("M_10_2026" if year == 2026 else f"M_12_{year}") not in name:
            raise ValueError("Wrong EIA-923 period")
        book = load_workbook(BytesIO(z.read(name)), read_only=True, data_only=True)
    plants = Counter()
    units = defaultdict(list)
    try:
        table = book["Page 1 Generation and Fuel Data"]
        columns = ("Plant Id", "Reported Fuel Type Code", "Net Generation (Megawatthours)", "YEAR")
        for pid, fuel, value, y in records(table, columns):
            if fuel == "NG":
                plants[int(pid)] += kwh(value, y, year)
        table = book["Page 4 Generator Data"]
        columns = (
            "Plant Id",
            "Generator Id",
            "Reported Prime Mover",
            "Net Generation Year To Date",
            "YEAR",
        )
        for pid, code, mover, value, y in records(table, columns):
            units[int(pid), str(code).strip()].append((mover, kwh(value, y, year)))
    finally:
        book.close()
    if not units or 99999 not in plants or len(plants) < 2:
        raise ValueError("Unexpected plant and generator coverage")
    return plants, units


def site_groups(rows):
    sites = defaultdict(list)
    for row in rows:
        if gas(row):
            sites[row.plant].append(row)
    return dict(sites)


def unchanged(annual, year):
    """Require identical operating gas units in three November files around the year."""
    first, middle, last = annual
    stable = set()
    for pid in first.keys() & middle.keys() & last.keys():
        sets = []
        for vintage in annual:
            entries = vintage[pid]
            if any(r.status != "OP" or not 0 < r.year < year - 1 for r in entries):
                break
            spec = {(r.code, r.mover, r.kw, r.summer_kw, r.year, r.month) for r in entries}
            if len(spec) != len(entries):
                raise ValueError("Duplicate generator")
            sets.append(spec)
        if len(sets) == 3 and sets[0] == sets[1] == sets[2]:
            stable.add(pid)
    return stable


def decompose(before, now, stable):
    """Plant IDs in both years, one year, or withheld in a non-site aggregate."""
    both = (before.keys() & now.keys()) - {99999}
    matched = stable & both

    def change(sites):
        return sum(now[k] - before[k] for k in sites)

    return {
        "total": sum(now.values()) - sum(before.values()),
        "same_id": change(both),
        "unchanged_units": change(matched),
        "unchanged_plants": len(matched),
        "entering_ids": sum(now[k] for k in now.keys() - before.keys()),
        "leaving_ids": sum(before[k] for k in before.keys() - now.keys()),
        "aggregate_row_change": now[99999] - before[99999],
    }


def potential(rows, year, through):
    """kWh if run at net summer rating from the middle of each start month."""
    hours = operating_hours(year, through, 0.5)
    return sum(r.summer_kw * int(hours[r.month - 1]) for r in rows)


def opening(year, through, annual, plans, before, now, units):
    """Screen expansions before using plant-by-fuel output. Keep unmatched starts visible."""
    eligible = [r for rows in annual[-1].values() for r in starts(rows, year, through)]
    if len(eligible) != len({r.key for r in eligible}):
        raise ValueError("Duplicated start")
    groups = site_groups(eligible)
    reasons = Counter()
    totals = Counter()
    combined = Counter()
    pairs = Counter()
    for pid, new in groups.items():
        if not any(map(turbines, new)):
            reason = "no_gas_turbine"
        elif (
            pid in before
            or pid in annual[0]
            or any(r.year < year for vintage in annual[1:] for r in vintage.get(pid, ()))
        ):
            reason = "prior_gas"
        elif any(
            r.year == year and r.month <= through and r.key not in {x.key for x in new}
            for vintage in annual[1:]
            for r in vintage.get(pid, ())
        ):
            reason = "other_units"
        elif pid not in now:
            reason = "missing_output"
        elif not all(r.summer_kw for r in new):
            reason = "missing_rating"
        else:
            reason = "included"
            actual = potential(new, year, through)
            counts = dict(
                plants=1,
                units=len(new),
                nameplate_kw=kw(new),
                net_kwh=now[pid],
                actual_date_kwh=actual,
                above_benchmark=int(now[pid] > actual),
            )
            totals.update(counts)
            if any(r.mover in {"CT", "CS", "CA"} for r in new):
                combined.update(counts)
            scheduled = plans.get(pid, [])
            if len(scheduled) != len({r.key for r in scheduled}):
                raise ValueError("Duplicate plan")
            if (
                len(scheduled) == len(new)
                and all(p.summer_kw for p in scheduled)
                and {(p.code, p.mover) for p in scheduled} == {(r.code, r.mover) for r in new}
            ):
                pairs.update(counts)
                pairs["plan_date_kwh"] += potential(scheduled, year, through)
                month = {r.code: r.month for r in new}
                rerun = [replace(p, month=month[p.code]) for p in scheduled]
                pairs["plan_rating_actual_date_kwh"] += potential(rerun, year, through)
        reasons[reason] += kw(new)
    # Independent coverage check. Do not add page 4 generation to page 1.
    unit_level = []
    for r in eligible:
        rows = units.get(r.key, ())
        if len(rows) == 1 and rows[0][0] == r.mover:
            unit_level.append(r)
    if not totals or reasons.total() != kw(eligible):
        raise ValueError("Empty or inconsistent start cohort")
    return {
        "through_month": through,
        "all_starts": len(eligible),
        "all_start_kw": kw(eligible),
        "page_4_exact_units": len(unit_level),
        "page_4_exact_kw": kw(unit_level),
        "screen_kw": dict(reasons),
        "new_turbine_sites": dict(totals),
        "including_combined_cycle": dict(combined),
        "same_set_scheduled": dict(pairs),
    }


def evaluate(history):
    groups = {}
    for key in ("new_turbine_sites", "including_combined_cycle", "same_set_scheduled"):
        pooled = Counter()
        for year in YEARS:
            row = history[str(year)]
            if row["openings"]["through_month"] != 12:
                raise ValueError("Partial year in annual comparison")
            pooled.update(row["openings"][key])
        groups[key] = dict(pooled)
    return groups


def collect(root):
    inventory = {}
    plans = {}
    output = {}
    history = {}
    for year in range(2018, 2027):
        nov = snapshot(root, "November", year)
        inventory[year] = site_groups(nov["Operating"])
        plans[year + 1] = site_groups(
            p for p in nov["Planned"] if p.year == year + 1 and p.kw and 1 <= p.month <= 12
        )
        output[year] = production(root, year)
    for year in (*YEARS, 2026):
        through = 12 if year in YEARS else 10
        dates = [inventory[t] for t in range(year - 1, min(year + 1, 2026) + 1)]
        before = output[year - 1][0]
        now, units = output[year]
        row = {"openings": opening(year, through, dates, plans[year], before, now, units)}
        if year in YEARS:
            row["change_kwh"] = decompose(before, now, unchanged(dates, year))
        history[str(year)] = row
    return history


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?")
    parser.add_argument("--show", action="store_true")
    args = parser.parse_args()
    name = "output-results.json"
    history = collect(args.root) if args.root else read(name)["years"]
    report({"years": history, "full_years_pooled": evaluate(history)}, name, args.show)
