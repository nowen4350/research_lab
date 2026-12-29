"""Monthly Census steel group × type quantities, checked against the published country totals."""

import json
import re
from collections import Counter
from datetime import date
from pathlib import Path
from zipfile import ZipFile

from openpyxl import load_workbook
from trade_forecast_data import BASE, FUTURE, HERE, LAST, ROOT, STEEL, check, sha, tag
from trade_forecast_early import ABSENT, Preliminary

FOLDER = ROOT.parent / "forms"
LEDGER = HERE / "trade_forecast_forms_inputs.json"
FIRST = 96  # January 2019
TYPES = "ASC"
GOODS = {
    "alloy_bars": ("A", "14", "BARS - HOT ROLLED"),
    "stainless_pipe": ("S", "21C&D", "STAINLESS PIPE & TUBING"),
    "carbon_wire": ("C", "23", "WIRE DRAWN"),
}
MAPS = ("012018", "2022", "2023", "2024", "2025", "2026")


def inputs():
    for kind, months in (("f", range(FIRST, LAST + 1)), ("p", range(108, FUTURE - 1))):
        for t in months:
            if kind == "p" and tag(t) in ABSENT:
                continue
            name = f"steel{kind}-excel_{tag(t)}.zip"
            yield name, STEEL + name
    for year in MAPS:
        name = f"aisi{year}hts.xlsx"
        yield name, BASE + "reference/codes/aisi/" + name
    yield "stlstruc.txt", BASE + "structures/stlstruc.txt"
    yield "steelprodcodes.html", BASE + "reference/steelprodcodes.html"
    yield "steelf-excel_1304.zip", STEEL + "steelf-excel_1304.zip"


def parse_line(line, t):
    check(len(line) == 153, "Unexpected detail width")
    check(line[151:153] + line[146:148] == tag(t) and line[149:151] == "20", "Wrong month")
    country = line[:4]
    check(
        country.isdigit() and ((country == "5700") == (line[5:35].strip() == "China")),
        "Country mismatch",
    )
    desc, sep, code = line[36:76].rpartition(".")
    desc = desc.rstrip(". ")
    kind = line[77]
    check(kind in TYPES and sep and code and desc, "Invalid product code")
    check(line[79:89].isdigit() and re.fullmatch(r"\d{10}\.\d{3}", line[118:132]), "Units")
    return country, (kind, code), desc, int(line[118:132].replace(".", "")), int(line[79:89])


def detail(archive, report):
    """Keep only sums by reported origin side and group. No individual country rows leave here."""
    early = isinstance(report, Preliminary)
    member = "pstldata.txt" if early else "fstldata.txt"
    t = report.t
    with ZipFile(archive) as files:
        entries = [entry for entry in files.infolist() if entry.filename.lower() == member]
        check(len(entries) == 1, "Missing or ambiguous steel detail")
        entry = entries[0]
        published = report.released if early else report.release
        if t < FUTURE:
            check(date(*entry.date_time[:3]) <= published, "Detail postdates release")
        lines = files.read(entry).decode("latin1").splitlines()
    seen, names = set(), {}
    kg, usd = Counter(), Counter()
    totals = {}
    for line in lines:
        country, cell, desc, weight, dollars = parse_line(line, t)
        check((country, cell) not in seen, "Duplicate detail record")
        seen.add((country, cell))
        kind, group = cell
        check(names.setdefault(group, desc) == desc, "Group definition changed")
        side = int(country != "5700")
        totals.setdefault(cell, [0, 0])[side] += weight
        kg[kind, side] += weight
        usd[kind, side] += dollars
    for kind, group, label in GOODS.values():
        check(names.get(group) == label and (kind, group) in totals, f"Missing {label} series")
    for j, kind in enumerate(TYPES):
        for table, field in [(kg, report.tonnes)] + ([] if early else [(usd, report.usd_k)]):
            check(abs(table[kind, 0] - 1000 * field[j]) <= 500, "China total mismatch")
            all_origins = table[kind, 0] + table[kind, 1]
            check(
                abs(all_origins - 1000 * (field[j] + field[j + 3])) <= 500, "World total mismatch"
            )
    return totals, len(lines)


def select(final):
    """Choose by China-origin weight during 2019, before the first prediction."""
    annual = [final[t] for t in range(FIRST, FIRST + 12)]
    results = {}
    for name, (kind, group, _) in GOODS.items():
        eligible = {
            key: sum(row[key][0] for row in annual)
            for key in annual[0]
            if key[0] == kind and all(row.get(key, (0,))[0] > 0 for row in annual)
        }
        check(eligible, "Empty selection")
        top = min(eligible, key=lambda key: (-eligible[key], key[1]))
        check(top == (kind, group), "2019 selection changed")
        results[name] = {"eligible": len(eligible), "kg_2019": eligible[top], "group": group}
    return results


def mappings(folder: Path):
    """Crosswalk audit only. Identify by official filename, not the worksheet tab."""
    result, prior = {}, {}
    for year in MAPS:
        name = f"aisi{year}hts.xlsx"
        sheet = load_workbook(folder / name, read_only=True, data_only=True).active
        current = {key: set() for key in GOODS}
        label = None
        for row in sheet.values:
            if row[0]:
                label = str(row[0]).strip()
            for key, (steel, _, desc) in GOODS.items():
                if label == desc and row[2] == steel:
                    hs = str(row[1])
                    check(re.fullmatch(r"\d{10}", hs) and hs not in current[key], "HTS line")
                    current[key].add(hs)
        check(all(current.values()), "Incomplete HTS map")
        result[name] = {
            key: {
                "lines": len(values),
                "added": sorted(values - prior.get(key, values)),
                "removed": sorted(prior.get(key, values) - values),
            }
            for key, values in current.items()
        }
        prior = current
    return result


def read_forms(panel, prelim, directory=FOLDER, *, verify=True):
    folder = directory / "input"
    manifest = {name: [url, sha((folder / name).read_bytes())] for name, url in inputs()}
    locked = json.loads(LEDGER.read_bytes()) if verify else None
    if verify:
        check(locked["documents"] == manifest, "Detail archive mismatch")
    final, early = {}, {}
    counts = Counter()
    for t in range(FIRST, FUTURE - 1):
        if t <= LAST:
            final[t], n = detail(folder / f"steelf-excel_{tag(t)}.zip", panel[t])
            counts["final"] += n
        if t >= 108 and t in prelim:
            early[t], n = detail(folder / f"steelp-excel_{tag(t)}.zip", prelim[t])
            counts["preliminary"] += n
    check(len(final) == 94 and len(early) == 78, "Missing detail months")
    with ZipFile(folder / "steelf-excel_1304.zip") as z:
        bad = z.read("fstldata.txt").splitlines()
        check(bad and {line[146:153] for line in bad} == {b"03 2013"}, "Recheck rejected archive")
    ledger = {
        "documents": manifest,
        "source_rows": dict(counts),
        "selection": select(final),
        "crosswalk": mappings(folder),
    }
    if verify:
        check(locked == ledger, "Detail audit changed")
    return final, early, ledger
