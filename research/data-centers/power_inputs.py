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


def panel(root):
    history = {k: {} for k in set(TECH.values())}
    for file, labels in PANELS.items():
        html = source(root, file).read_text()
        for line in re.findall(r"<tr>(.*?)</tr>", html, re.S):
            cells = [
                s.strip().replace(",", "") for s in re.findall(r"<td [^>]*>([^<>]*)</td>", line)
            ]
            if not cells or cells[0] not in {"2024", "2025"}:
                continue
            year = cells[0]
            for tech, mw, cf in zip(labels, cells[1::2], cells[2::2], strict=True):
                if tech is None:
                    continue
                if year in history[tech] or not cf.endswith("%") or not 0 < float(cf[:-1]) <= 100:
                    raise ValueError("Annual capacity table format changed")
                history[tech][year] = {"summer_mw": float(mw), "cf_pct": float(cf[:-1])}
    if not all(set(x) == {"2024", "2025"} for x in history.values()):
        raise ValueError("Missing EIA technology-year")
    return history


def national(root, filename, msn):
    data = {}
    with source(root, filename).open(newline="") as f:
        for row in csv.DictReader(f):
            if row["MSN"] != msn:
                continue
            code = int(row["YYYYMM"])
            if row["Unit"] != "Million Kilowatthours" or code in data:
                raise ValueError("Bad EIA unit or duplicate month")
            data[code] = float(row["Value"]) / 1000
    output = {str(y): round(data[100 * y + 13], 6) for y in (2019, 2024, 2025)}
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


def fraction(year, month, delay=0):
    """Fraction of 2030 after the event month. Retirement uses the same convention."""
    if year <= 0 or not 1 <= month <= 12 or delay < 0:
        raise ValueError("Invalid month")
    return min(12, max(0, (2031 - year - delay) * 12 - month)) / 12


def values(record, field):
    return str(record[field] or "").strip()


def units(sheet):
    rows = sheet.iter_rows(values_only=True)
    if "November 2026" not in str(next(rows)[0]):
        raise ValueError("Wrong generator vintage")
    next(rows)
    fields = [" ".join(str(x).split()) for x in next(rows)]
    for row in rows:
        record = dict(zip(fields, row, strict=True))
        if not record["Plant ID"] and record["Generator ID"] is None:
            continue
        yield record


def aggregate(records):
    stats = Counter()
    profiles = {tech: Counter() for tech in set(TECH.values())}
    seen = set()
    for planned, record in records:
        status = values(record, "Status")
        prefix = "Planned Operation" if planned else "Planned Retirement"
        year = int(values(record, prefix + " Year") or 0)
        if planned and not 0 < year <= 2030:
            continue
        tech = TECH.get(values(record, "Technology"))
        mw = float(values(record, "Net Summer Capacity (MW)") or 0)
        if not planned and not status.startswith("(OP)"):
            if tech and status.startswith("(OA)"):
                stats["expected_return_mw"] += mw
                month = int(values(record, prefix + " Month") or 6)
                share = 1 - fraction(year, month) if 0 < year <= 2030 else 1
                profiles[tech]["return_2030"] += mw * share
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
            if (year, month) <= (2026, 11):
                stats["already_due_mw"] += mw
            t["new"] += mw
            t["new_2030"] += mw * fraction(year, month)
            t["late_2030"] += mw * fraction(year, month, 1)
            if status.startswith(("(V)", "(U)", "(TS)")):
                t["started_2030"] += mw * fraction(year, month)
        else:
            stats["operating"] += 1
            t["operating"] += mw
            if 0 < year <= 2030:
                stats["retirements"] += 1
                if not month:
                    stats["missing_retirement_month_mw"] += mw
                t["retire"] += mw
                t["retire_2030"] += mw * fraction(year, month or 6)
    return {tech: {k: round(x, 5) for k, x in c.items()} for tech, c in profiles.items()}, {
        k: round(x, 3) for k, x in stats.items()
    }


def run(root):
    history = panel(root)
    file = archive(root, "november_generator2026.xlsx")
    book = load_workbook(file, read_only=True, data_only=True)
    try:
        fleet, stats = aggregate(
            (name == "Planned", r) for name in ("Operating", "Planned") for r in units(book[name])
        )
    finally:
        book.close()
    if not all(p.get("operating", 0) > 0 for p in fleet.values()) or not stats["plans"]:
        raise ValueError("No units in scope")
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
