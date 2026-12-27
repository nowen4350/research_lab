"""Seal and reproduce the BTOS comparisons with fixed vintages, rows and forecast horizons."""

import hashlib
import json
import re
import sys
from pathlib import Path

from openpyxl import load_workbook

HERE = Path(__file__).resolve().parent
DOC = HERE / "firms-plan.md"
CODE = HERE / "firm_plan.py"
LOCK = HERE / "firms-lock.json"
DATES = [202524, 202525, 202526, *range(202601, 202622)]
LATER = list(range(202622, 202626))
SIZES = "ABCDEFG"
HORIZONS = (13, 12, 14)


def sha(file):
    with file.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def digest(rows):
    return hashlib.sha256((json.dumps(rows, separators=(",", ":")) + "\n").encode()).hexdigest()


def ticks(v):
    """Hundredths of a percentage point. Suppressions remain missing."""
    m = re.fullmatch(r"(\d+)\.(\d{1,2})%", str(v).strip())
    if m is None:
        if v is not None and re.search(r"\d", str(v)):
            raise ValueError("Check numerical representation")
        return None
    t = 100 * int(m[1]) + int(m[2].ljust(2, "0"))
    if not 0 <= t <= 10000:
        raise ValueError("Invalid percentage")
    return t


def catalog(path, sheet=0, questions=(7, 28)):
    w = load_workbook(path, read_only=True, data_only=True)
    try:
        tab = w.worksheets[sheet]
        if tab.title != ("Response Estimates", "Response Standard Errors")[sheet]:
            raise ValueError("Changed table")
        rows = tab.values
        header = next(rows)
        split = header.index("Question ID")
        order = [header.index(str(d)) for d in DATES + LATER]
        out = {}
        for row in rows:
            q, answer = str(row[split]), str(row[split + 2])
            if answer != "1" or q not in {str(i) for i in questions}:
                continue
            k = tuple(str(v) for v in row[:split]) + (int(q),)
            if k in out or "intelligence" not in row[split + 1].lower():
                raise ValueError("Verify series identity")
            if int(q) in (7, 8, 28) and row[split + 3] != "Yes":
                raise ValueError("Affirmative option expected")
            out[k] = [ticks(row[i]) for i in order]
        if not out:
            raise ValueError("No series")
        return out
    finally:
        w.close()


def sectors(cells):
    return sorted({i for i, j, _q in cells if i.isdigit() and j in SIZES})


def forecasts(cells, h):
    for i in sectors(cells):
        for j in SIZES:
            for r in range(len(DATES) - h):
                u = cells[i, j, 7][r]
                e = cells[i, j, 28][r]
                if u is not None and e is not None:
                    # Each forecast stored in half-basis-point ticks
                    # with factor two, i.e. 200 ticks per percentage point.
                    yield [i, j, r, h, 2 * u, 2 * e, u + e]


def freeze(root, cells=None):
    if cells is None:
        cells = catalog(root / "joint.xlsx")
    if len(sectors(cells)) != 19:
        raise ValueError("Review sectors")
    locked = list(row for h in HORIZONS for row in forecasts(cells, h))
    return {
        "plan": sha(DOC),
        "program": sha(CODE),
        "joint": sha(root / "joint.xlsx"),
        "dates": DATES,
        "horizons": list(HORIZONS),
        "sectors": sectors(cells),
        "cells": [sum(1 for row in locked if row[3] == h) for h in HORIZONS],
        "tests": [
            "current beats intention",
            "midpoint beats both",
            "upward bias",
            "majority of gaps narrow",
            "manufacturing gap narrows",
        ],
        "forecasts": digest(locked),
    }


if __name__ == "__main__":
    print(json.dumps(freeze(Path(sys.argv[1]) / "scale-firms/work"), indent=2))
