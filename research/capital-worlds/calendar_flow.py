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
EXPECTED = "b6194eff29d42c04a695285668e598762e16884ba39560c12a68facf3525d863"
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


def daily_ledger(rows):
    days = defaultdict(Counter)
    for row in rows:
        require(row.first == row.last, "Expected service days")
        days[row.first][row.buyer] += row.kg
    return days


def actual(days, start, end):
    selected = defaultdict(Counter)
    for i in range((end - start).days + 1):
        day = start + i * DAY
        selected[day.month].update(days.get(day, {}))
    return selected


def largest_shift(months, selected, start, end, name):
    """Skip any route with no volume on one side, so its absent fraction is free."""
    worst = F(0)
    for m, days, n in bins(start, end):
        if days == n:
            continue
        a, b = (group(months[y, m], name) for y in (start.year - 1, start.year))
        x, y = (group(v[m], name) for v in selected)
        for k in a.keys() & b.keys():
            if a[k] and b[k]:
                worst = max(worst, abs(F(x[k], a[k]) - F(y[k], b[k])))
    return worst


def audit(rows, months):
    days = daily_ledger(rows)
    counts = defaultdict(Counter)
    rescues = Counter()
    for start, end, calls in predict(months):
        selected = [
            actual(days, start.replace(year=y), end.replace(year=y))
            for y in (start.year - 1, start.year)
        ]
        a, b = (sum(sum(values.values()) for values in window.values()) for window in selected)
        change = b - a
        groups = ["all", str(start.year)]
        if (start.month, start.day) == (3, 10):
            groups.append("march10")
        missed, open_calls = set(), set()
        for k, (lo, hi) in calls.items():
            label = call(lo, hi)
            wrong = label != "open" and label != call(change, change)
            outside = not lo <= change <= hi
            require(not k.endswith("_100") or not outside, "Unrestricted envelope missed")
            if label == "open":
                open_calls.add(k)
            if wrong:
                missed.add(k)
            for g in groups:
                counts[g, k].update(
                    n=1,
                    fall=int(change < 0),
                    calls=int(label != "open"),
                    wrong=int(wrong),
                    outside=int(outside),
                )
        for p in DRIFTS:
            national, two, each = (calls[f"{x}_{p}"] for x in GROUPS)
            require(
                each[0] <= two[0] <= national[0] <= national[1] <= two[1] <= each[1],
                "Non-nested bounds",
            )
            for g in groups:
                rescues[g, p] += int(f"total_{p}" in missed and f"each_{p}" in open_calls)
        for name in GROUPS[:2]:
            fails = largest_shift(months, selected, start, end, name) > F(1, 20)
            for g in groups:
                c = counts[g, name + "_5"]
                c["assumption_fails"] += int(fails)
                if name + "_5" not in open_calls:
                    c["called_fail"] += int(fails)
                    lo, hi = calls[name + "_5"]
                    c["called_outside"] += int(not lo <= change <= hi)

    def row(g, k):
        c = counts[g, k]
        return [c["calls"], c["wrong"], c["n"] - c["calls"], c["outside"]]

    result = {
        "columns": (
            "called, wrong, open, change outside band. Last for calendar means unequal to point"
        ),
        "order": list(DRIFTS),
        "series": {},
    }
    for g in ("all", "march10", *map(str, PAIRS)):
        require(
            counts[g, "calendar"]["n"] == (558 if g == "all" else 6 if g == "march10" else 93),
            "Date count",
        )
        result["series"][g] = {
            "falls": counts[g, "calendar"]["fall"],
            "calendar": row(g, "calendar"),
            **{k: [row(g, f"{k}_{p}") for p in DRIFTS] for k in GROUPS},
            "national_wrong_each_open": [rescues[g, p] for p in DRIFTS],
            "called_with_broken_5": [counts[g, k + "_5"]["called_fail"] for k in GROUPS[:2]],
            "called_outside_5": [counts[g, k + "_5"]["called_outside"] for k in GROUPS[:2]],
            "fails_5_total_two": [counts[g, k + "_5"]["assumption_fails"] for k in GROUPS[:2]],
        }
    return result


def margins(folder):
    """Three origin groups. Use only the four cumulative dates in each year."""
    docs = manifest("arrival")
    monitors = [100 * y + m for y in (2024, 2025) for m in (2, 3, 8, 9)]
    names = [f"uibe-{p}.pdf" for p in monitors] + [f"un-156-2024{m:02}.json" for m in range(3, 10)]
    verify(folder, {k: docs[k] for k in names})

    def vector(v):
        x = [v[US], v[BR], v[WORLD] - v[US] - v[BR]]
        require(all(z >= 0 and z == int(z) for z in x), "Expected integer kg")
        return list(map(int, x))

    def diff(now, then):
        return [b - a for a, b in zip(then, now, strict=True)]

    by_period = {}
    for p in monitors:
        pdf = PdfReader(folder / f"uibe-{p}.pdf")
        text = "\n".join(pdf.pages[i - 1].extract_text() for i in (2, 3, 5, 6, 9, 10))
        by_period[p] = vector(table(text, p)[0])

    def year(y):
        a, b, c, d = (by_period[100 * y + m] for m in (2, 3, 8, 9))
        return [diff(b, a), diff(c, b), diff(d, c)]

    un = []
    for m in range(3, 10):
        amounts, _, stats = trade(folder, CN, 202400 + m)
        require(stats["estimated"] == 0, "Estimated weight")
        un.append(
            vector({US: amounts.get(US, 0), BR: amounts.get(BR, 0), WORLD: sum(amounts.values())})
        )
    first = [un[0], list(map(sum, zip(*un[1:-1], strict=True))), un[-1]]
    return first, year(2024), year(2025)


def china(old, new):
    require(
        all(len(row) == 3 and min(row) >= 0 for row in old + new) and len(old) == len(new) == 3,
        "Expected three months or month groups",
    )
    core = sum(new[1]) - sum(old[1])
    us_core = new[1][0] - old[1][0]
    ends = [edge(zip(old[m], new[m], strict=True)) for m in (0, 2)]
    us = [edge([(old[m][0], new[m][0])]) for m in (0, 2)]
    gross, overlap, paired = (sum(e[i] for e in ends) for i in (0, 2, 3))
    base = core - gross
    us_base = us_core + sum(e.new for e in us)
    shared_us = sum(e.pooled for e in us)
    require(
        base < 0 < base + paired and 0 < us_base < shared_us and paired < overlap,
        "Expected a contested calendar",
    )
    return {
        "core": core,
        "unrestricted_low": base,
        "national_overlap": overlap,
        "route_overlap": paired,
        "us_unrestricted_high": us_base,
        "us_overlap": shared_us,
        "zero_drift_threshold_national_routes_US": [
            str(F(base + overlap, overlap)),
            str(F(base + paired, paired)),
            str(F(shared_us - us_base, shared_us)),
        ],
        "spread_at_5": str(F(20 * base + 19 * overlap, 20 * (overlap - paired))),
        "scenarios": [
            [
                p,
                h,
                str(envelope(core, ends, F(p, 100), F(h, 100))[0]),
                str(envelope(us_core, us, F(p, 100))[1]),
            ]
            for p, h in (
                (0, 0),
                (0, 100),
                (2, 100),
                (3, 100),
                (5, 100),
                (5, 50),
                (5, 0),
                (10, 0),
                (100, 100),
            )
        ],
    }


def build(root, lock):
    rows = fixed_inputs(root)
    months = by_month(rows)
    require(commitment(months) == lock, "Prediction commitment changed")
    first, alt, last = margins(root / FOLDER / "inputs")
    return {
        "quantity": "kg, March, April-August, September by US, Brazil and all other origins",
        "prior": first,
        "prior_monitor": alt,
        "current": last,
        "scenarios": "drift points, spread points, minimum change kg, maximum US change kg",
        "main": china(first, last),
        "other": china(alt, last),
        "inspections": audit(rows, months),
    }


def confirm(data, lock):
    require(
        lock["bands"] == 558 * 22
        and lock["windows"] == 558
        and lock["sha256"] == "1b1a2c01ccb9f4d8b913caf62a30e6a9d0bf1bab630f91800dc79733e2b73c0f",
        "Lock shape",
    )
    for key, reference in (("main", "prior"), ("other", "prior_monitor")):
        require(data[key] == china(data[reference], data["current"]), "Flow or envelope changed")
    series = data["inspections"]["series"]
    require(data["inspections"]["order"] == list(DRIFTS), "Drift grid")
    all_windows = series["all"]
    require(set(series) == {"all", "march10", *map(str, PAIRS)}, "Year coverage")

    def add(parts):
        if isinstance(parts[0], int):
            return sum(parts)
        return [add(col) for col in zip(*parts, strict=True)]

    for key in (
        "falls",
        "calendar",
        "total",
        "two",
        "each",
        "national_wrong_each_open",
        "fails_5_total_two",
        "called_with_broken_5",
        "called_outside_5",
    ):
        require(add([series[str(y)][key] for y in PAIRS]) == all_windows[key], "Year totals")
    for g, s in series.items():
        n = 558 if g == "all" else 6 if g == "march10" else 93
        for k in GROUPS:
            require(len(s[k]) == len(DRIFTS) and s[k][-1][-1] == 0, "Unrestricted miss")
            for count, wrong, abstain, outside in s[k]:
                require(
                    count + abstain == n and 0 <= wrong <= count <= n and wrong <= outside <= n,
                    "Impossible counts",
                )
            require(
                [r[0] for r in s[k]] == sorted((r[0] for r in s[k]), reverse=True),
                "Non-nested calls",
            )
        require(s["total"][-1] == s["each"][-1] == s["two"][-1], "Disagreement with no assumptions")


def check(folder=HERE, root=None):
    lock = json.loads((folder / "calendar-lock.json").read_text())
    raw = (folder / "calendar-flow.json").read_bytes()
    data = json.loads(raw)
    require(hashlib.sha256(raw).hexdigest() == EXPECTED, "Public result digest")
    confirm(data, lock)
    print("Two source comparisons, six year pairs and 558 inspection windows checked.")
    if root is not None:
        recomputed = build(root, lock)
        require(render(recomputed) == raw, "Calendar results changed")
        print(
            "19 private inputs, 12,276 locked bands and calls, "
            "exact daily audit and two volume comparisons matched."
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    args = parser.parse_args()
    check(root=args.root)
