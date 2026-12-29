"""Exact timing envelopes for two dated flow ledgers. Volumes in kilograms."""

import argparse
import hashlib
import json
from calendar import monthrange
from collections import Counter, defaultdict
from datetime import date, timedelta
from fractions import Fraction as F
from pathlib import Path
from typing import NamedTuple

from pypdf import PdfReader
from soy_annual import trade
from soy_arrival import WORLD, table
from soy_inputs import FOLDER, manifest, render, verify
from soy_routes import BR, CN, US, require
from soy_shipping import CHINA, us_series

HERE = Path(__file__).parent
PAIRS = (2018, 2019, 2023, 2024, 2025, 2026)
DRIFTS = (0, 5, 10, 15, 25, 50, 100)
GROUPS = ("total", "two", "each")
DAY = timedelta(days=1)


class Edge(NamedTuple):
    old: int
    new: int
    pooled: int
    matched: int


def edge(rows):
    """Each row pairs the two full monthly amounts for a route."""
    old = new = matched = 0
    for a, b in rows:
        require(min(a, b) >= 0, "Negative route")
        old += a
        new += b
        matched += min(a, b)
    return Edge(old, new, min(old, new), matched)


def envelope(core, edges, drift, spread=F(1)):
    """Independent boundary months. 'core' is the signed change in whole months."""
    require(0 <= drift <= 1 and 0 <= spread <= 1, "Timing parameters")
    width = min(1 - drift, spread)
    lo = hi = core
    for a, b, pooled, matched in edges:
        kept = (1 - drift) * pooled - width * (pooled - matched)
        lo += kept - a
        hi += b - kept
    return lo, hi


def fixed_inputs(root):
    names = ("inspection-2017.csv", "inspection-2022.csv", "sruw-w49i.json", "inspect.html")
    folder = root / FOLDER / "inputs"
    docs = manifest("shipping")
    verify(folder, {k: docs[k] for k in names})
    rows, n = us_series(folder, False)
    require(n == 114300 and len(rows) == 21636, "Inspection census")
    return rows


def by_month(rows):
    """Discard service day before constructing any scenarios."""
    months = defaultdict(Counter)
    for row in rows:
        months[row.first.year, row.first.month][row.buyer] += row.kg
    return dict(months)


def group(amounts, method):
    if method == "each":
        return amounts
    total = sum(amounts.values())
    if method == "total":
        return Counter(total=total)
    require(method == "two", "Unknown aggregation")
    return Counter(china=amounts[CHINA], rest=total - amounts[CHINA])


def windows():
    for year in PAIRS:
        for offset in range(93):
            start = date(year, 3, 1) + offset * DAY
            yield start, start + 179 * DAY


def bins(start, end):
    """Yield whole and partial months with inclusive day counts."""
    require(start.year == end.year and start <= end, "Within-year date range")
    for m in range(start.month, end.month + 1):
        n = monthrange(start.year, m)[1]
        lo = start.day if m == start.month else 1
        hi = end.day if m == end.month else n
        yield m, hi - lo + 1, n


def call(lo, hi):
    require(lo <= hi, "Empty band")
    return "down" if hi < 0 else "flat_up" if lo >= 0 else "open"


def predict(months):
    """Use monthly volume only. Keep private records out of the public digest."""
    for start, end in windows():
        core, point = 0, F(0)
        edges = {g: [] for g in GROUPS}
        for m, days, n in bins(start, end):
            a, b = (months[y, m] for y in (start.year - 1, start.year))
            diff = sum(b.values()) - sum(a.values())
            point += F(diff * days, n)
            if days == n:
                core += diff
                continue
            for g in GROUPS:
                x, y = group(a, g), group(b, g)
                edges[g].append(edge((x[k], y[k]) for k in x.keys() | y.keys()))
        records = {"calendar": (point, point)}
        for g in GROUPS:
            for d in DRIFTS:
                records[f"{g}_{d}"] = envelope(core, edges[g], F(d, 100))
        yield start, end, records


def commitment(months):
    digest = hashlib.sha256()
    n = 0
    for start, end, records in predict(months):
        for name, (lo, hi) in records.items():
            row = (str(start), str(end), name, str(lo), str(hi), call(lo, hi))
            digest.update(("|".join(row) + "\n").encode("ascii"))
            n += 1
    require(n == 558 * 22, "Empty or incomplete calendar")
    return {"windows": n // 22, "bands": n, "sha256": digest.hexdigest()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(commitment(by_month(fixed_inputs(args.root))), indent=2))
