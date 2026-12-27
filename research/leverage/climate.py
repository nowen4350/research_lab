"""Decompose annual California fossil generation and bound backup in a shortfall."""

import argparse
import hashlib
import json
from pathlib import Path

from openpyxl import load_workbook

from data.evidence import anchors, archived, read

HERE = Path(__file__).parent
COLUMNS = (
    "Total System Electric Generation",
    "Total In-State Generation",
    "CA Hydroelectric",
    "CA Coal",
    "CA Oil",
    "CA Natural Gas",
    "CA Petroleum Coke",
    "CA Solar PV",
    "Net Imports *",
)


def dispatch(lost, extra_load, clean, backup):
    """All entries describe the same period and location in deliverable MWh."""
    if any(type(x) is not int or x < 0 for x in (lost, extra_load, clean, backup)):
        raise ValueError("Negative or fractional dispatch")
    need = max(0, lost + extra_load - clean)
    fossil = min(backup, need)
    return [fossil, need - fossil]


def portfolio(levels):
    if list(levels) != [str(i) for i in range(2001, 2026)]:
        raise ValueError("Use all 25 annual records in order")
    points = {}
    for y, row in levels.items():
        total, state, hydro, coal, oil, gas, coke, solar, imports = row
        if any(type(x) is not int or x < 0 for x in row) or abs(total - state - imports) > 2:
            raise ValueError("Recheck total, net imports and rounding")
        fossil = coal + oil + gas + coke
        other = state - fossil - hydro - solar
        if other < 0:
            raise ValueError("Negative other generation")
        points[y] = [total, hydro, fossil, solar, imports, other, total - state - imports]
    changes = {
        y: [a - b for a, b in zip(points[y], points[str(int(y) - 1)], strict=True)]
        for y in list(points)[1:]
    }
    groups = {}
    for name, sign in [("hydro_down", -1), ("hydro_up", 1), ("unchanged", 0)]:
        sample = {y: v for y, v in changes.items() if (v[1] > 0) - (v[1] < 0) == sign}
        groups[name] = {
            "n": len(sample),
            "fossil_up": [int(y) for y, v in sample.items() if v[2] > 0],
        }
    return {
        "columns": list(COLUMNS),
        "rounded_gwh": levels,
        "delta_order": [
            "system",
            "hydro",
            "fossil",
            "solar_pv",
            "net_imports",
            "other_in_state",
            "rounding",
        ],
        "delta_gwh": changes,
        "groups": groups,
        "hypothetical_fossil_and_unserved_mwh": [
            dispatch(100, 20, c, b) for c, b in [(30, 100), (30, 40), (120, 40)]
        ],
    }


def extract(root):
    manifest = read(HERE / "climate-files.json")
    root = root / "climate/v1"
    for key in ["army", "cite", "qiu", "cec", "ces"]:
        source = manifest[key]
        anchors(archived(root, key, source), source, compact=True)
    record = manifest["series"]
    path = root / record["path"]
    if (
        path.stat().st_size != record["bytes"]
        or hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]
    ):
        raise ValueError("Check workbook version")
    book = load_workbook(path, data_only=True, read_only=True)
    try:
        data = list(book[record["sheet"]].iter_rows(max_row=19, max_col=26, values_only=True))
    finally:
        book.close()
    rows = {r[0]: r[1:] for r in data[2:]}
    if data[1][1:] != ("GWh",) * 25 or len(rows) != 17:
        raise ValueError("Units or keys changed")
    levels = {
        str(year): [round(rows[name][i]) for name in COLUMNS] for i, year in enumerate(data[0][1:])
    }
    return portfolio(levels)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path)
    p.add_argument("--print-json", action="store_true")
    args = p.parse_args()
    if args.print_json and args.root:
        print(json.dumps(extract(args.root), indent=2))
        return
    expected = read(HERE / "climate.json")
    if (
        portfolio(expected["rounded_gwh"]) != expected
        or args.root
        and extract(args.root) != expected
    ):
        raise ValueError("Rebuild the reported comparison")
    print(
        "Checked 25 years, 24 changes, three backup cases",
        expected["groups"],
        "and six source files" if args.root else "from saved data",
    )


if __name__ == "__main__":
    main()
