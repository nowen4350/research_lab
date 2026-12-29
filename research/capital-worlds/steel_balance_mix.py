"""Two calendar years, one unknown vector of material intensities. No fitted trends."""

import math
from fractions import Fraction as F
from itertools import combinations

from trade_forecast_data import check


def crossing(a, b):
    """Weight on a that mixes two signed quantities to zero, for opposite signs."""
    return b / (b - a)


def candidates(points):
    """Vertices and edge intersections of the hull with x=0, y=0 and x=y.

    Coordinates are the first deficit and the cumulative deficit, in short tons.
    Nonnegative baseline tonnage shares sum to one, so any mixture lies in the hull.
    All pairs suffice even if the hull is a line or some points are redundant.
    """
    for name, (x, y) in points.items():
        yield x, y, {name: F(1)}
    for (a, (x, y)), (b, (z, t)) in combinations(points.items(), 2):
        for v, w in ((x, z), (y, t), (x - y, z - t)):
            if v * w < 0:
                h = crossing(v, w)
                yield h * x + (1 - h) * z, h * y + (1 - h) * t, {a: h, b: 1 - h}


def dual(points):
    """Every convex combination of the two deficits is a lower bound on their max."""
    lines = [(x - y, y) for x, y in points.values()]
    weights = [F(0), F(1)]
    for (u, v), (s, t) in combinations(lines, 2):
        if u != s and 0 < (h := (t - v) / (u - s)) < 1:
            weights.append(h)
    return max((min(u * h + v for u, v in lines), h) for h in weights)


def least_peak(points):
    """Give an attaining mix and independently certify its global lower bound."""
    x, y, mix = min(candidates(points), key=lambda p: max(p[0], p[1]))
    value, weight = dual(points)
    check(value == max(x, y), "Inconsistent primal and dual inventory requirements")
    return max(F(0), value), mix, weight


def deficits(supply, counts, *, optimistic=False):
    """The constant term is a possible stable non-can use. It has no prescribed share."""
    a, b, c = supply
    check(min(a, b, c) > 0 and counts, "No material balance")
    d = F(1, 2) if optimistic else F(0)
    a, b, c = a - d, b + d, c + d
    points = {"fixed_other": (a - b, 2 * a - b - c)}
    for key, (p, q, r) in counts.items():
        check(key not in points and min(p, q, r) > 0, "Invalid category")
        x = a * (q - d) / (p + d) - b
        points[key] = (x, x + a * (r - d) / (p + d) - c)
    return points


def rounded(value):
    return float(round(value, 6))


def stocks(supply, counts):
    """Free storage through each year. Positive gaps are requirements less supply."""
    points = deficits(supply, counts)
    _, a, b = supply
    opening, mix, weight = least_peak(points)
    # Scale both years' requirements by the same factor. Maximum feasible scale
    # for zero opening = reciprocal of the minimum peak requirement/supply.
    relative = {name: (x / a, y / (a + b)) for name, (x, y) in points.items()}
    overhang, _, _ = least_peak(relative)
    first = []
    carry = []
    for x, y, weights in candidates(points):
        if x == 0:
            first.append(y)
        if max(x, y) <= 0:
            carry.append((-x, weights))
    check(bool(carry) == (opening == 0), "Starting stock feasibility")
    outcome = {
        "minimum_opening": rounded(opening),
        # Max over the simplex also is attained. Put all the weight on an
        # extreme category at its hardest deadline.
        "maximum_required_opening": rounded(max(F(0), *(max(p) for p in points.values()))),
        "minimum_opening_optimistic_rounding": rounded(
            least_peak(deficits(supply, counts, optimistic=True))[0]
        ),
        "uniform_requirement_cut_pct_to_avoid_opening": rounded(100 * overhang / (1 + overhang)),
        "min_second_gap_if_first_balances": rounded(min(first)) if first else None,
        "min_year_one_stock_if_zero_opening": None,
    }
    if opening > 0:
        outcome["attaining_base_shares"] = {k: rounded(v) for k, v in mix.items()}
        outcome["dual_weight_on_first_gap"] = rounded(weight)
    else:
        addition, weights = min(carry, key=lambda p: p[0])
        outcome["min_year_one_stock_if_zero_opening"] = rounded(addition)
        outcome["attaining_base_shares"] = {k: rounded(v) for k, v in weights.items()}
    return outcome


def mix_interval(old, new, units):
    """Sharp single-year range over nonnegative loadings with unrestricted composition."""
    check(
        old > 0 and new > 0 and units and all(a > 0 and b > 0 for a, b in units.values()),
        "Mix scope",
    )
    gaps = {k: F(old * b, a) - new for k, (a, b) in units.items()}
    return {
        "low": math.floor(min(gaps.values())),
        "high": math.ceil(max(gaps.values())),
        "low_category": min(gaps, key=gaps.get),
        "high_category": max(gaps, key=gaps.get),
    }


def two_years(levels, units, cans):
    out = {}
    for start in (2014, 2021):
        years = range(start, start + 3)
        supply = [levels[y] for y in years]
        # The general-line file changes coverage after 2022.
        fine = {
            key: [units[y][key] for y in years]
            for key in units[start]
            if start == 2014 or key not in ("aerosol", "other_general")
        }
        coarse = {k: [cans[str(y)][i] for y in years] for i, k in enumerate(("human", "pet"))}
        if start == 2014:
            coarse["general"] = [units[y]["aerosol"] + units[y]["other_general"] for y in years]
        out[str(start)] = {"fine": stocks(supply, fine), "coarse": stocks(supply, coarse)}
    return out
