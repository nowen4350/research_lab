"""How often did falling orders go unreplaced before 2025? Unweighted physical lines."""

from collections import defaultdict
from fractions import Fraction as F
from statistics import median

from adjustment_panel import point, split
from offset_lock import digest
from offset_rules import panel, percent, seasonal
from trade_tape import CHINA, ZERO, read_month


def rates(r, missing):
    """Full product denominators, including worst cases for unmatched outcomes."""
    high, shock = r["high"], r["shock"]
    fail = r["below_half"]["hits"]
    persistent = r["persists"]["hits"]
    no_dec = fail - r["persists"]["n"]
    if not high >= shock >= fail >= persistent or min(no_dec, missing) < 0 or not shock:
        raise ValueError("Invalid or empty screen")
    return {
        "high": high,
        "missing": missing,
        "shock": shock,
        "shock_pct": percent(shock, high),
        "joint": fail,
        "joint_pct": percent(fail, high),
        "conditional_pct": percent(fail, shock),
        "joint_range": [percent(fail + m, high + missing) for m in (0, missing)],
        "persistent": persistent,
        "unmatched_december": no_dec,
        "persistent_range": [
            percent(persistent + m, high + missing) for m in (0, missing + no_dec)
        ],
    }


def contributions(a, b):
    """Split the interaction equally using exact fractions."""
    x, y = F(a["shock"], a["high"]), F(b["shock"], b["high"])
    f, g = F(a["joint"], a["shock"]), F(b["joint"], b["shock"])
    changes = {
        "change": y * g - x * f,
        "incidence": (y - x) * (f + g) / 2,
        "conditional": (g - f) * (x + y) / 2,
    }
    if changes["change"] != changes["incidence"] + changes["conditional"]:
        raise ArithmeticError("Rate decomposition")
    return {k: float(round(100 * v, 6)) for k, v in changes.items()}


def screen(base, total, new, now):
    """Apply the joint decline and shortfall rule to any one focal origin."""
    loss = base - new
    return 10 * loss >= 3 * base and loss < 2 * (total - now)


def controls(rows, base, now):
    groups = defaultdict(lambda: [[], []])
    for r in rows:
        b = r.line
        if b.group == "middle":
            continue
        if b.group == "high":
            qty, hit, side = b.china, r.short, 0
        else:
            countries = base.origin[b.code]
            main = min((k for k in countries if k != CHINA), key=lambda k: (-countries[k][0], k))
            qty = countries[main][0]
            if 4 * qty < b.total:
                continue
            new = now.origin[b.code].get(main, ZERO)[0]
            hit = screen(qty, b.total, new, r.total)
            side = 1
        band = min(3, 4 * qty // b.total)
        groups[b.heading, band][side].append(hit)
    cells = [c for c in groups.values() if all(c)]
    n = sum(len(x) for x, _ in cells)
    m = sum(len(y) for _, y in cells)
    if not n or not m:
        raise ValueError("No control cells")
    joint = sum(sum(x) for x, _ in cells)
    adjusted = sum(len(x) * F(sum(y), len(y)) for x, y in cells)
    return {
        "cells": len(cells),
        "high": n,
        "joint": joint,
        "eligible_controls": sum(len(y) for _, y in groups.values()),
        "controls": m,
        "control_joint": sum(sum(y) for _, y in cells),
        "high_pct": percent(joint, n),
        "weighted_control_pct": float(round(100 * adjusted / n, 6)),
        "difference_points": float(round(100 * (joint - adjusted) / n, 6)),
    }


def alternative_group(qs):
    """Concentration of positive quantities from all origins other than mainland China."""
    total = sum(qs)
    if not total:
        return "none"
    return "concentrated" if 2 * sum(q * q for q in qs) >= total * total else "spread"


def balance(cells):
    """Average within-cell differences. Weight each cell by its smaller side."""
    paired = [(key, a, b) for key, (a, b) in cells.items() if a and b]
    n = sum(min(len(a), len(b)) for _, a, b in paired)
    if not n:
        return {"cells": 0, "weight": 0}
    by_heading = defaultdict(lambda: [0, F(0)])
    high = low = F(0)
    for key, a, b in paired:
        w = min(len(a), len(b))
        v, z = w * F(sum(a), len(a)), w * F(sum(b), len(b))
        high += v
        low += z
        by_heading[key[0]][0] += w
        by_heading[key[0]][1] += v - z
    delta = high - low
    leave = [(delta - d) / (n - w) for w, d in by_heading.values() if w < n]
    return {
        "cells": len(paired),
        "headings": len(by_heading),
        "weight": n,
        "concentrated_hits": sum(sum(a) for _, a, _ in paired),
        "spread_hits": sum(sum(b) for _, _, b in paired),
        "difference_exact": [delta.numerator, (delta.denominator * n)],
        "concentrated": sum(len(a) for _, a, _ in paired),
        "spread": sum(len(b) for _, _, b in paired),
        "concentrated_pct": float(round(100 * high / n, 6)),
        "spread_pct": float(round(100 * low / n, 6)),
        "difference_points": float(round(100 * delta / n, 6)),
        "leave_heading_out": [float(round(100 * x, 6)) for x in (min(leave), max(leave))]
        if leave
        else None,
    }


def alternatives(rows, base):
    """Exploratory exercise using the same lines and coverage as the joint outcome."""
    counts = defaultdict(list)
    distribution = defaultdict(list)
    bands = defaultdict(lambda: [[], []])
    scales = defaultdict(lambda: [[], []])
    for r in rows:
        line = r.line
        if line.group != "high":
            continue
        other = [t[0] for c, t in base.origin[line.code].items() if c != CHINA and t[0] > 0]
        if sum(other) != line.outside or len(other) != line.origins:
            raise ArithmeticError("Outside volume or count")
        label = alternative_group(other)
        n = len(other)
        category = next(
            name
            for limit, name in (
                (0, "none"),
                (1, "one"),
                (3, "two_three"),
                (9, "four_nine"),
                (n, "ten_plus"),
            )
            if n <= limit
        )
        counts[category].append(r)
        distribution[label].append(r)
        if not n:
            continue
        if label == "concentrated" and 2 * max(other) < line.outside:
            raise ArithmeticError("Concentration implies at least half at one origin")
        group = int(label == "spread")
        band = (20 * line.china - 5 * line.total) // (2 * line.total)
        size = len(str(line.total)) - 1
        bands[line.heading, band][group].append(r.short)
        scales[line.heading, band, size][group].append(r.short)

    def summary(cases):
        return {
            k: {
                "high": len(v),
                "shock": sum(r.shock for r in v),
                "joint": sum(r.short for r in v),
                "joint_pct": percent(sum(r.short for r in v), len(v)),
            }
            for k, v in sorted(cases.items())
        }

    # Keep exactly the matched heading, share and size cells. Then remove
    # just the size dimension from weighting, without adding observations.
    restricted = defaultdict(lambda: [[], []])
    for (heading, band, _), (a, b) in scales.items():
        if a and b:
            restricted[heading, band][0].extend(a)
            restricted[heading, band][1].extend(b)
    return {
        "by_count": summary(counts),
        "by_concentration": summary(distribution),
        "matched": balance(bands),
        "same_lines_without_size": balance(restricted),
        "including_size": balance(scales),
    }


def describe(history, unit):
    """Compare 2025 with ten past windows. Use unrounded counts for ranking."""
    past = [history[str(y)]["units"][unit] for y in range(2015, 2025)]
    after = history["2025"]["units"][unit]
    answer = {}
    for key, top, bottom in [
        ("shock", "shock", "high"),
        ("joint", "joint", "high"),
        ("conditional", "joint", "shock"),
    ]:
        values = [F(a[top], a[bottom]) for a in past]
        target = F(after[top], after[bottom])
        answer[key] = {
            "median_pct": float(round(100 * median(values), 6)),
            "maximum_pct": float(round(100 * max(values), 6)),
            "below_2025": sum(t < target for t in values),
        }
    bottom = F(after["joint"], after["high"] + after["missing"])
    upper = [F(k["joint"] + k["missing"], k["high"] + k["missing"]) for k in past]
    answer["robust_joint"] = {
        "upper_past_pct": float(round(100 * max(upper), 6)),
        "lower_2025_pct": float(round(100 * bottom, 6)),
        "below_2025": sum(x < bottom for x in upper),
    }
    answer["change_2024_25_points"] = contributions(past[-1], after)
    return answer


def flags(rows):
    """Match on code, short description and reporting unit in both comparison sets."""
    return {
        (r.line.code, r.line.desc, r.line.unit): (r.shock, r.short)
        for r in rows
        if r.line.group == "high"
    }


def paired(before, now):
    common = before.keys() & now.keys()
    if not common:
        raise ValueError("No shared high-exposure products")
    out = {"n": len(common)}
    for j, label in enumerate(("shock", "joint")):
        earlier = {k for k in common if before[k][j]}
        later = {k for k in common if now[k][j]}
        out[label] = {
            "both": len(earlier & later),
            "earlier_only": len(earlier - later),
            "later_only": len(later - earlier),
            "neither": len(common - earlier - later),
            "earlier_pct": percent(len(earlier), len(common)),
            "later_pct": percent(len(later), len(common)),
            "difference_points": percent(len(later) - len(earlier), len(common)),
        }
    return out


def history(root, tail, reader=read_month):
    """At most two old windows and one old calendar year need to be carried forward."""
    audit = {}

    def tape(y, m):
        when = f"{y}{m:02}"
        t = reader(root, when)
        audit[when + "_yr"] = t.checks
        return t

    data = {}
    observations = defaultdict(dict)
    before = base = last = None
    for year in range(2013, 2026):
        if year in tail:
            current, annual = tail[year]
        else:
            current = seasonal(tape(year, 4), tape(year, 7))
            annual = tape(year, 12) if year > 2013 else None
        if year >= 2015:
            fixed, _ = panel(before, base)
            summary, rows = point(fixed, current, last, annual)
            summary["forecast_lines"] = len(fixed)
            summary["forecast_digest"] = digest(fixed)
            summary["units"] = {}
            for u, subset in split(rows).items():
                observations[u][str(year)] = flags(subset)
                r = summary["reports"][u]
                missing = summary["missing"].get(u + "_high", 0)
                summary["units"][u] = rates(r, missing) | {
                    "matched": controls(subset, base, current),
                    "alternatives": alternatives(subset, base),
                }
            data[str(year)] = summary
        before, base, last = base, current, annual
    return {
        "audit": audit,
        "windows": data,
        "paired": {
            u: {y: paired(a, grid["2025"]) for y, a in grid.items() if y != "2025"}
            for u, grid in observations.items()
        },
        "comparison": {u: describe(data, u) for u in ("NO", "KG")},
    }
