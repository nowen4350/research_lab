"""Build a national supply ledger from EIA and read LBNL's US demand scenarios."""

import argparse
import csv
import re
from collections import Counter
from pathlib import Path

from ledger import archive, report
from openpyxl import load_workbook
from pypdf import PdfReader

# EPM tables 6.07.A and B in publication order. Keep only matched technologies.
PANELS = {
    "capA.html": ("coal", "gas_cc", "gas_gt", "gas_steam", "gas_engine", None, None, None),
    "capB.html": (
        "geothermal",
        "hydro",
        "nuclear",
        None,
        None,
        "solar_pv",
        "solar_heat",
        "wind",
        None,
    ),
}
TECH = {
    "Coal Integrated Gasification Combined Cycle": "coal",
    "Conventional Steam Coal": "coal",
    "Natural Gas Fired Combined Cycle": "gas_cc",
    "Natural Gas Fired Combustion Turbine": "gas_gt",
    "Natural Gas Steam Turbine": "gas_steam",
    "Natural Gas Internal Combustion Engine": "gas_engine",
    "Geothermal": "geothermal",
    "Conventional Hydroelectric": "hydro",
    "Nuclear": "nuclear",
    "Solar Photovoltaic": "solar_pv",
    "Solar Thermal with Energy Storage": "solar_heat",
    "Solar Thermal without Energy Storage": "solar_heat",
    "Offshore Wind Turbine": "wind",
    "Onshore Wind Turbine": "wind",
}


def source(root, name):
    return archive(root, name, "supply-files.json")


def panel(root, years=(2024, 2025)):
    wanted = set(map(str, years))
    history = {k: {} for k in set(TECH.values())}
    for file, labels in PANELS.items():
        html = source(root, file).read_text()
        for line in re.findall(r"<tr>(.*?)</tr>", html, re.S):
            cells = [
                s.strip().replace(",", "") for s in re.findall(r"<td [^>]*>([^<>]*)</td>", line)
            ]
            if not cells or cells[0] not in wanted:
                continue
            year = cells[0]
            for tech, mw, cf in zip(labels, cells[1::2], cells[2::2], strict=True):
                if tech is None:
                    continue
                if year in history[tech] or not cf.endswith("%") or not 0 < float(cf[:-1]) <= 100:
                    raise ValueError("Annual capacity table format changed")
                history[tech][year] = {"summer_mw": float(mw), "cf_pct": float(cf[:-1])}
    if not all(set(x) == wanted for x in history.values()):
        raise ValueError("Missing EIA technology-year")
    return history


def national(root, filename, msn, years=(2019, 2024, 2025)):
    data = {}
    with source(root, filename).open(newline="") as f:
        for row in csv.DictReader(f):
            if row["MSN"] != msn:
                continue
            code = int(row["YYYYMM"])
            if row["Unit"] != "Million Kilowatthours" or code in data:
                raise ValueError("Bad EIA unit or duplicate month")
            data[code] = float(row["Value"]) / 1000
    output = {str(y): round(data[100 * y + 13], 6) for y in years}
    for y in (2025, 2026):
        keys = [100 * (y - 1) + m for m in (10, 11, 12)] + [100 * y + m for m in range(1, 10)]
        output[f"year_to_sep_{y}"] = round(sum(data[k] for k in keys), 6)
    return output


def demand(root):
    book = PdfReader(source(root, "lbnl.pdf"))
    page = " ".join((book.pages[9].extract_text() + book.pages[10].extract_text()).split())

    def quantity(pattern):
        found = re.findall(pattern, page)
        if len(found) != 1:
            raise ValueError(f"Missing or ambiguous LBNL quantity {pattern}")
        return int(found[0])

    return {
        "dc_2024": quantity(r"data center electricity use in 2024 is (\d+) terawatt-hours"),
        "other_increment_conditional": quantity(
            r"non-data center load growth will increase (\d+) TWh"
        ),
        "dc_2030": {
            k: quantity(p + r" (\d+) ")
            for k, p in {
                "reference": "Reference Case",
                "low": "Compounded Uncertainty—Low",
                "high": "Compounded Uncertainty—High",
                "consolidated": "Consolidated Deployment",
                "inference": "High Inference Energy",
            }.items()
        },
    }


def fraction(year, month, delay=0, *, target=2030):
    """Fraction of the target year after the event month. Retirement uses the same convention."""
    if year <= 0 or not 1 <= month <= 12 or delay < 0:
        raise ValueError("Invalid month")
    return min(12, max(0, (target + 1 - year - delay) * 12 - month)) / 12


def values(record, field):
    return str(record[field] or "").strip()


def units(sheet, vintage):
    rows = sheet.iter_rows(values_only=True)
    if f"November {vintage}" not in str(next(rows)[0]):
        raise ValueError("Wrong generator vintage")
    if vintage >= 2020:
        next(rows)  # Older files go directly from the title to the column headers.
    fields = [" ".join(str(x).split()) for x in next(rows)]
    for row in rows:
        record = dict(zip(fields, row, strict=True))
        if not record["Plant ID"] and record["Generator ID"] is None:
            continue
        yield record


def aggregate(records, *, vintage=2026):
    target = vintage + 4
    stats = Counter()
    profiles = {tech: Counter() for tech in set(TECH.values())}
    seen = set()
    for planned, record in records:
        status = values(record, "Status")
        prefix = "Planned Operation" if planned else "Planned Retirement"
        year = int(values(record, prefix + " Year") or 0)
        if planned and not 0 < year <= target:
            continue
        tech = TECH.get(values(record, "Technology"))
        mw = float(values(record, "Net Summer Capacity (MW)") or 0)
        if not planned and not status.startswith("(OP)"):
            if tech and status.startswith("(OA)"):
                stats["expected_return_mw"] += mw
                month = int(values(record, prefix + " Month") or 6)
                share = 1 - fraction(year, month, target=target) if 0 < year <= target else 1
                profiles[tech][f"return_{target}"] += mw * share
            continue
        if not tech:
            label = "plans" if planned else "operating"
            storage = values(record, "Energy Source Code") == "MWH" or "Storage" in values(
                record, "Technology"
            )
            stats[label + ("_storage_mw" if storage else "_other_omitted_mw")] += mw
            continue
        key = values(record, "Plant ID"), values(record, "Generator ID")
        if not all(key) or key in seen or mw < 0:
            raise ValueError("Ambiguous or invalid generator")
        seen.add(key)
        if not mw:
            stats["zero_or_blank_summer_units"] += 1
            stats["their_nameplate_mw"] += float(values(record, "Nameplate Capacity (MW)") or 0)
            continue
        t = profiles[tech]
        month = int(values(record, prefix + " Month") or 0)
        if planned:
            stats["plans"] += 1
            if (year, month) <= (vintage, 11):
                stats["already_due_mw"] += mw
            t["new"] += mw
            t[f"new_{target}"] += mw * fraction(year, month, target=target)
            t[f"late_{target}"] += mw * fraction(year, month, 1, target=target)
            if status.startswith(("(V)", "(U)", "(TS)")):
                t[f"started_{target}"] += mw * fraction(year, month, target=target)
        else:
            stats["operating"] += 1
            t["operating"] += mw
            if 0 < year <= target:
                stats["retirements"] += 1
                if not month:
                    stats["missing_retirement_month_mw"] += mw
                t["retire"] += mw
                t[f"retire_{target}"] += mw * fraction(year, month or 6, target=target)
    return {tech: {k: round(x, 5) for k, x in c.items()} for tech, c in profiles.items()}, {
        k: round(x, 3) for k, x in stats.items()
    }


def fleet_snapshot(root, vintage, manifest):
    file = archive(root, f"november_generator{vintage}.xlsx", manifest)
    book = load_workbook(file, read_only=True, data_only=True)
    try:
        fleet, stats = aggregate(
            (
                (name == "Planned", r)
                for name in ("Operating", "Planned")
                for r in units(book[name], vintage)
            ),
            vintage=vintage,
        )
    finally:
        book.close()
    if not all(p.get("operating", 0) > 0 for p in fleet.values()) or not stats["plans"]:
        raise ValueError("No units in scope")
    return fleet, stats


def run(root):
    history = panel(root)
    fleet, stats = fleet_snapshot(root, 2026, "grid-files.json")
    return {
        "observed_mw_and_cf": history,
        "net_summer_mw": fleet,
        "audit": stats,
        "demand_twh": demand(root),
        "us_end_use_twh": national(root, "energy.csv", "ELTCPUS"),
        "us_net_generation_twh": national(root, "us_gen.csv", "ELETPUS"),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--show", action="store_true")
    args = p.parse_args()
    report(run(args.root), "power-inputs.json", args.show)
