"""Observed monthly loading at new US gas turbine sites after commercial start. Exploratory."""

from argparse import ArgumentParser
from calendar import month_name, monthrange
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import partial
from io import BytesIO
from math import fsum
from pathlib import Path
from statistics import median
from zipfile import ZipFile

from calendar_fleet import YEARS, kw, snapshot, starts, turbines
from ledger import archive, read, report
from opening_output import kwh, records, site_groups
from openpyxl import load_workbook

LAST = 2026 * 12 + 9  # October 2026, counting months from January of year zero.
WINDOWS = {"1-3": (1, 3), "4-6": (4, 6), "7-12": (7, 12), "1-12": (1, 12)}
TEST_MONTHS = 6  # A later unit may generate before its own commercial date.
FREQUENCY = "Respondent Frequency"


@dataclass
class Plant:
    """Gas-coded net kWh from page 1. A month is absent when every row is blank."""

    annual: int
    months: dict
    frequency: set


@dataclass(frozen=True)
class Site:
    combined: bool
    units: tuple  # (month index, net summer kW)
    later: tuple  # Month indices of gas units entering in later years.
    output: dict
    frequency: dict
    nameplate: int

    @property
    def first(self):
        return min(m for m, _ in self.units)

    @property
    def staggered(self):
        return len({m for m, _ in self.units}) > 1

    @property
    def summer(self):
        return sum(size for _, size in self.units)

    def potential(self, index):
        """kWh at summer rating. A unit counts for half of its commercial month."""
        year, month = divmod(index, 12)
        hours = 24 * monthrange(year, month + 1)[1]
        return sum(s * hours * (1 if m < index else 0.5) for m, s in self.units if m <= index)


def monthly(rows, year, has_frequency):
    """Combine movers and check the monthly columns against the annual column."""
    plants = {}
    for pid, fuel, reported, total, *rest in rows:
        if fuel != "NG":
            continue
        plant = plants.setdefault(int(pid), Plant(0, {}, set()))
        plant.annual += kwh(total, reported, year)
        for m, value in enumerate(rest[:12]):
            if isinstance(value, (int, float)):
                index = year * 12 + m
                plant.months[index] = plant.months.get(index, 0) + kwh(value, reported, year)
        if has_frequency:
            plant.frequency.add(str(rest[12]).strip())
    if len(plants) < 2:
        raise ValueError("Unexpected plant coverage")
    return plants


def production(root, year):
    with ZipFile(archive(root, f"f923_{year}.zip", "output-files.json")) as z:
        (name,) = [n for n in z.namelist() if "Schedules_2_3_4_5" in n and n.endswith(".xlsx")]
        if ("M_10_2026" if year == 2026 else f"M_12_{year}") not in name:
            raise ValueError("Wrong EIA-923 period")
        book = load_workbook(BytesIO(z.read(name)), read_only=True, data_only=True)
    columns = ["Plant Id", "Reported Fuel Type Code", "YEAR", "Net Generation (Megawatthours)"]
    columns += [f"Netgen {m}" for m in month_name[1:]]
    if year < 2026:  # The preliminary file has no frequency column.
        columns.append(FREQUENCY)
    try:
        rows = records(book["Page 1 Generation and Fuel Data"], columns)
        return monthly(rows, year, year < 2026)
    finally:
        book.close()


def operating(root, year):
    return site_groups(snapshot(root, "November", year)["Operating"])


def screen(year, inventory, output):
    """Apply the opening_output rules: a gas turbine, no earlier gas and complete ratings."""
    before, now = output[year - 1], output[year]
    for pid, rows in inventory[year + 1].items():
        new = starts(rows, year, 12)
        keys = {r.key for r in new}
        seen = [r for v in (year, year + 1) for r in inventory[v].get(pid, ())]
        if (
            not any(map(turbines, new))
            or pid in before
            or pid in inventory[year - 1]
            or any(r.year < year or (r.year == year and r.key not in keys) for r in seen)
            or pid not in now
            or not all(r.summer_kw for r in new)
        ):
            continue
        found = {
            (r.key, r.year * 12 + r.month - 1)
            for v in range(year + 1, 2027)
            for r in inventory[v].get(pid, ())
            if r.year > year and r.month
        }
        years = [y for y in range(year, 2027) if pid in output[y]]
        yield (
            Site(
                any(r.mover in {"CT", "CS", "CA"} for r in new),
                tuple((r.year * 12 + r.month - 1, r.summer_kw) for r in new),
                tuple(sorted({m for _, m in found})),
                {k: v for y in years for k, v in output[y][pid].months.items()},
                {y: output[y][pid].frequency for y in years},
                kw(new),
            ),
            now[pid].annual,
        )


def reconcile(year, pairs):
    """The screened set must match the published annual opening cohort exactly."""
    expected = read("output-results.json")["years"][str(year)]["openings"]["new_turbine_sites"]
    got = {
        "plants": len(pairs),
        "units": sum(len(s.units) for s, _ in pairs),
        "nameplate_kw": sum(s.nameplate for s, _ in pairs),
        "net_kwh": sum(annual for _, annual in pairs),
    }
    if any(expected[k] != v for k, v in got.items()):
        raise ValueError(f"Opening cohort changed in {year}")
    for site, annual in pairs:
        total = sum(v for k, v in site.output.items() if k // 12 == year)
        if abs(total - annual) > 1000:
            raise ValueError("Monthly output does not sum to the annual value")


def exclusion(site, months):
    """Return the first reason a site cannot supply a complete window, or None."""
    end = site.first + months
    if any(
        site.frequency.get(y) != {"M"} for y in range(site.first // 12, min(end // 12, 2025) + 1)
    ):
        return "not_monthly_reporter"
    if end > LAST:
        return "window_incomplete"
    if any(m <= end + TEST_MONTHS for m in site.later):
        return "later_unit"
    if any(site.first + k not in site.output for k in range(1, months + 1)):
        return "missing_month"
    return None


def profile(sites, months):
    """Pooled output and potential for each month relative to the first commercial month."""
    rows = {}
    for k in range(months + 1):
        there = [s for s in sites if s.first + k in s.output]
        rows[str(k)] = {
            "sites": len(there),
            "net_kwh": sum(s.output[s.first + k] for s in there),
            "potential_kwh": sum(s.potential(s.first + k) for s in there),
        }
    return rows


def loading(rows, first, last):
    window = [rows[str(k)] for k in range(first, last + 1)]
    return fsum(r["net_kwh"] for r in window) / fsum(r["potential_kwh"] for r in window)


def summarize(rows):
    """Loading by window. With 24 months, compare each window with the same months a year on."""
    out = {"loading_pct": {"0": round(100 * loading(rows, 0, 0), 2)}}
    for name, (a, b) in WINDOWS.items():
        out["loading_pct"][name] = round(100 * loading(rows, a, b), 2)
    if "24" in rows:
        out["year_two_loading_pct"] = {}
        out["relative_to_year_two_pct"] = {}
        for name, (a, b) in WINDOWS.items():
            later = loading(rows, a + 12, b + 12)
            out["year_two_loading_pct"][name] = round(100 * later, 2)
            out["relative_to_year_two_pct"][name] = round(100 * loading(rows, a, b) / later, 2)
        ratio = loading(rows, 1, 12) / loading(rows, 13, 24)
        # A straight line from zero to full use over R <= 12 months loses R/24 of year one.
        # This restates the annual shortfall. It does not show that output followed a line.
        out["equivalent_linear_ramp_months"] = round(24 * (1 - ratio), 2)
    return out


def spread(sites, months):
    """Site medians, and the effect of dropping any single site from the pooled ratios."""
    own = [profile([s], months) for s in sites]
    out = {
        "site_median_loading_pct": {
            name: round(100 * median(loading(r, *w) for r in own), 2) for name, w in WINDOWS.items()
        }
    }
    if months == 24:
        drop = [summarize(profile(sites[:i] + sites[i + 1 :], months)) for i in range(len(sites))]
        out["leave_one_out_relative_pct"] = {
            name: [
                min(d["relative_to_year_two_pct"][name] for d in drop),
                max(d["relative_to_year_two_pct"][name] for d in drop),
            ]
            for name in WINDOWS
        }
        # First month at 80% of the site's own year-two average loading.
        out["sites_reaching_80pct_of_year_two_by_month"] = {
            str(k): sum(
                any(loading(r, m, m) >= 0.8 * loading(r, 13, 24) for m in range(1, k + 1))
                for r in own
            )
            for k in (1, 2, 3, 6, 12)
        }
        out["sites_below_year_two"] = {
            name: sum(loading(r, a, b) < loading(r, a + 12, b + 12) for r in own)
            for name, (a, b) in WINDOWS.items()
        }
    return out


def describe(sites):
    sizes = sorted(s.summer / 1000 for s in sites)
    return {
        "sites": len(sites),
        "units": sum(len(s.units) for s in sites),
        "summer_mw": round(fsum(sizes), 1),
        "site_mw_min_median_max": [sizes[0], round(median(sizes), 1), sizes[-1]],
        "staggered_sites": sum(s.staggered for s in sites),
    }


def commissioning(sites):
    """Output before the first commercial month, visible only within the opening year."""
    totals = [sum(v for k, v in s.output.items() if k < s.first) for s in sites]
    return {
        "monthly_reporters": len(sites),
        "sites_with_positive_output": sum(t > 0 for t in totals),
        "net_kwh": sum(totals),
    }


def cohort(sites, months):
    reasons = Counter(exclusion(s, months) or "included" for s in sites)
    kept = [s for s in sites if exclusion(s, months) is None]
    rows = profile(kept, months)
    result = {
        "screen_sites": dict(reasons),
        **describe(kept),
        "months": rows,
        "summary": summarize(rows),
        "spread": spread(kept, months),
    }
    single = [s for s in kept if not s.staggered]
    result["one_entry_month"] = {"sites": len(single), **summarize(profile(single, months))}
    return result


def analyze(sites):
    out = {}
    for name, combined in (("combined_cycle", True), ("simple_cycle", False)):
        group = [s for s in sites if s.combined == combined]
        reporters = [s for s in group if s.frequency[s.first // 12] == {"M"}]
        out[name] = {
            "all_sites": describe(group),
            "before_commercial_month": commissioning(reporters),
            "balanced_12": cohort(group, 12),
            "balanced_24": cohort(group, 24),
        }
    return out


def panel(root):
    with ProcessPoolExecutor(max_workers=6) as pool:
        span = range(YEARS[0] - 1, 2027)
        made = pool.map(partial(production, root), span)
        lists = pool.map(partial(operating, root), span)
        output = dict(zip(span, made, strict=True))
        inventory = dict(zip(span, lists, strict=True))
    return inventory, output


def openings(inventory, output):
    sites = []
    for year in YEARS:
        pairs = list(screen(year, inventory, output))
        reconcile(year, pairs)
        sites += [s for s, _ in pairs]
    return analyze(sites)


def rescore(saved):
    """Recompute pooled summaries from saved monthly totals. Site spreads need the raw files."""
    return {
        tech: {
            k: {**v, "summary": summarize(v["months"])} if k.startswith("balanced") else v
            for k, v in row.items()
        }
        for tech, row in saved.items()
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path, nargs="?", help="omit to rescore the saved monthly totals")
    p.add_argument("--show", action="store_true")
    args = p.parse_args()
    name = "ramp-output.json"
    report(openings(*panel(args.root)) if args.root else rescore(read(name)), name, args.show)
