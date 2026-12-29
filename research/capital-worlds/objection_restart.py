"""Calendar test of the later, expressly combined 23-request claim.

All reported production is reserved. Actual production at Great Lakes is
restricted to 2020 Q1. Incremental capacity there can return after a lag.
All calculations internal to the dispatch are in thousands of US net tons.
"""

import json
import re
from datetime import date, timedelta
from math import fsum

from objection_sources import fold, pdf_pages
from objection_supply import NET, US, US_CAP

FACTOR = 1000 * NET
CLAIM = 8_000_000
BUNDLE = 425_000
START = date(2020, 4, 1)


def reports(folder):
    src = json.loads((folder / "restart.json").read_text())
    q1 = src["q1_release_2021_2020"]
    filing = src["june_filing_2021_2020"]
    q2, h1 = filing["q2"], filing["h1"]
    if [q2[1], h1[1]] != src["q2_2020_release"] or any(q1[j] + q2[j] != h1[j] for j in (0, 1)):
        raise ValueError("Flat-Rolled quarters disagree")
    pdf_pages(
        folder / "CSIreview.pdf",
        {
            12: ["April 2020", "23 more exclusion", "425,000 metric tons"],
            13: [
                "eight million MT",
                "internal demand",
                "combined quantity",
                "23 pending",
                "18,000 to 36,000",
            ],
        },
    )
    earlier = pdf_pages(
        folder / "X2020.pdf",
        {
            32: [f"{v / 1000:.1f} million tons of raw steel" for v in US_CAP.values()],
            33: [
                "Great Lakes Works were indefinitely idled in March",
                "one of the blast furnaces at Granite City Works",
            ],
            134: ["Raw Steel Production", "9,313"],
        },
    )
    later = pdf_pages(
        folder / "X2021.pdf",
        {
            12: ["In December 2021", "permanently idled", "3.8 million net tons"],
            122: ["Raw Steel Production", "Flat-Rolled 13,200 17,000"],
        },
    )
    names = [
        "Gary, IN",
        "Great Lakes, MI",
        "Mon Valley, PA",
        "Granite City, IL",
        "Total Flat-Rolled facilities",
    ]

    def read(text, label, n):
        cells = fold(text).split(fold(label), 1)[1].split()[:n]
        if any(not re.fullmatch(r"—|[0-9,]+", s) for s in cells):
            raise ValueError("Changed mill table")
        return [int(s.replace(",", "").replace("—", "0")) for s in cells]

    values = [read(later[122], n, 2) for n in names]
    if [v[1] for v in values] != [read(earlier[134], n, 1)[0] for n in names]:
        raise ValueError("Changed 2020 production history")
    sites, periods = {}, {}
    for j, y in enumerate([2021, 2020]):
        sites[y] = {s: v[j] for s, v in zip(US, values[:-1], strict=True)}
        if sum(sites[y].values()) != values[-1][j]:
            raise ValueError("Site total")
        periods[y] = [q1[j], q2[j], values[-1][j] - h1[j]]
    return sites, periods


def calendar(year):
    return (date(year, 1, 1), date(year, 4, 1), date(year, 7, 1), date(year + 1, 1, 1))


def pieces(a, b, start, end):
    length = (b - a).days
    inside = max(0, (min(b, end) - max(a, start)).days)
    return inside, length - inside


def profile(year, start, end, capacities=US_CAP):
    edges = calendar(year)
    days = (edges[-1] - edges[0]).days
    slots = []
    for j, (a, b) in enumerate(zip(edges[:-1], edges[1:], strict=True)):
        for site, annual in capacities.items():
            if site == "lakes" and a >= START:
                continue
            for inside, length in zip((True, False), pieces(a, b, start, end), strict=True):
                if length:
                    slots.append((site, j, inside, length * annual / days))
    return slots


def spare(sites, periods, slots):
    """Extremize residual on one interval. Check both the plan and a dual bound."""
    import numpy as np
    from scipy.optimize import linprog

    matrix = np.asarray(
        [[s == name for s, j, i, c in slots] for name in sites]
        + [[j == k for s, j, i, c in slots] for k in range(len(periods))],
        float,
    )
    rhs = np.asarray([*sites.values(), *periods], float)
    rates = np.asarray([c for s, j, i, c in slots])
    inside = np.asarray([i for s, j, i, c in slots], float)
    gross = rates @ inside
    result = []
    for sign in (-1, 1):
        cost = sign * inside
        fit = linprog(cost, A_eq=matrix, b_eq=rhs, bounds=[(0, c) for c in rates], method="highs")
        if not fit.success:
            raise ValueError("Annual and quarterly background incompatible")
        prices = fit.eqlin.marginals
        bound = prices @ rhs + rates @ np.minimum(cost - matrix.T @ prices, 0)
        err = max(
            np.max(abs(matrix @ fit.x - rhs)), -min(fit.x), max(fit.x - rates), abs(fit.fun - bound)
        )
        if err > 1e-7:
            raise ValueError("Residual certificate")
        result.append(max(0, float(gross - inside @ fit.x)))
    return result


def budget(start, end, sites, periods):
    if not START <= start < end <= date(2022, 1, 1):
        raise ValueError("Window outside annual reports")
    values = [spare(sites[y], periods[y], profile(y, start, end)) for y in sites if y <= end.year]
    return [fsum(v[j] for v in values) * FACTOR for j in (0, 1)]


def regional(start, end, lag=0):
    if lag is None:
        return 0.0
    if lag < 0:
        raise ValueError("Negative lag")
    active = start + timedelta(days=lag)
    return fsum(
        US_CAP["lakes"]
        * FACTOR
        * pieces(date(y, 1, 1), date(y + 1, 1, 1), active, end)[0]
        / (date(y + 1, 1, 1) - date(y, 1, 1)).days
        for y in (2020, 2021)
    )


def smooth(start, end, periods):
    """Spread each feasible plant-period allocation evenly across its days."""
    active = sum(US_CAP.values()) - US_CAP["lakes"]
    total = 0.0
    for year, produced in periods.items():
        edges = calendar(year)
        daily = active / (edges[-1] - edges[0]).days
        for a, b, qty in zip(edges[:-1], edges[1:], produced, strict=True):
            if b > START:
                total += pieces(a, b, start, end)[0] * (daily - qty / (b - a).days)
    return total * FACTOR


def ranges(days):
    if not days:
        return []
    start = last = days[0]
    groups = []
    for day in days[1:]:
        if (day - last).days > 1:
            groups.append([start.isoformat(), last.isoformat()])
            start = day
        last = day
    return [*groups, [start.isoformat(), last.isoformat()]]


def combined(folder):
    sites, periods = reports(folder)
    active = sum(US_CAP.values()) - US_CAP["lakes"]
    starts = [START + timedelta(days=k) for k in range(92)]
    annual = {a: budget(a, a + timedelta(days=365), sites, periods) for a in starts}
    cases = {}
    for lag in (None, 0, 56, 180):

        def extra(a, lag=lag):
            return regional(a, a + timedelta(days=365), lag)

        spans = {a: [v + extra(a) for v in pair] for a, pair in annual.items()}
        low = min(x[0] for x in spans.values())
        high = max(x[1] for x in spans.values())
        cases["idle" if lag is None else str(lag)] = {
            "t": [low, high],
            "selected_t": {a.isoformat(): v for a, v in spans.items() if a.day == 1},
            "possible_eight": ranges([a for a, (lo, hi) in spans.items() if hi >= CLAIM]),
            "certain_eight": ranges([a for a, (lo, hi) in spans.items() if lo >= CLAIM]),
            "bundle_fraction": [BUNDLE / high, BUNDLE / low],
        }
    # A different, demanding contract. All tonnes due within 56 days.
    rush = [budget(a, a + timedelta(days=56), sites, periods) for a in starts]

    # Guarantee a level monthly call with stock carried forward. For every
    # historical placement and each prefix there must be enough free capacity.
    def guaranteed(a):
        def through(m):
            year = 2020 + (a.month + m - 1) // 12
            b = date(year, (a.month + m - 1) % 12 + 1, 1)
            return budget(a, b, sites, periods)[0] / m, smooth(a, b, periods) / m

        monthly, level = zip(*(through(m) for m in range(1, 13)), strict=True)
        return {
            "equal_monthly_t": min(monthly),
            "first_binding": monthly.index(min(monthly)) + 1,
            "level_output_monthly_t": min(level),
            "level_binding": level.index(min(level)) + 1,
        }

    trough = periods[2020][1] * 366 / 91
    # For delays below one quarter all lagged days are in the leap year.
    step = US_CAP["lakes"] * FACTOR / 366
    transition = (cases["0"]["t"][1] - CLAIM) / step
    if not 0 < transition < 90:
        raise ValueError("Lag outside linear interval")
    return {
        "raw_knt": sites,
        "q1_q2_h2_knt": periods,
        "starts": len(starts),
        "q2_rate_t_per_year": {
            "output": trough * FACTOR,
            "idle": (active - trough) * FACTOR,
            "immediate": (active + US_CAP["lakes"] - trough) * FACTOR,
            "lakes_share_to_eight": (CLAIM / FACTOR + trough - active) / US_CAP["lakes"],
        },
        "years": cases,
        "eight_lag_days": transition,
        "level_output_immediate_t": max(
            smooth(a, a + timedelta(days=365), periods) + regional(a, a + timedelta(days=365))
            for a in starts
        ),
        "idle_56_days": {
            "min_t": min(x[0] for x in rush),
            "max_t": max(x[1] for x in rush),
            "certain_bundle": ranges(
                [a for a, (lo, hi) in zip(starts, rush, strict=True) if lo >= BUNDLE]
            ),
        },
        "idle_monthly": {a.isoformat(): guaranteed(a) for a in starts if a.day == 1},
        "target_t_per_month": BUNDLE / 12,
    }
