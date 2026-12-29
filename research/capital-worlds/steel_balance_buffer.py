"""Minimum usable carry if an observed stream is the whole supply envelope.

Entries are upper limits. Unused metal can go elsewhere. No stock loss,
conversion loss, shipping delay or re-export is charged in the best case.
"""

from fractions import Fraction
from itertools import accumulate
from math import ceil

from trade_forecast_data import check


def reserves(entries, need):
    """Return exact opening and capacity, and one binding interval [i,j).

    The maximum deficit on a prefix requires opening stock. Every interval
    requires its deficit in stock at the start, hence an equal capacity.
    These bounds are jointly attainable. Retain as much as fits after demand.
    Each reset to the cap lasts at least until the next reset by the interval
    inequalities. Before the first reset the prefix inequalities suffice.
    """
    check(
        len(entries) == len(need) > 0 and min(entries) >= 0 and min(need) >= 0,
        "Invalid monthly quantities",
    )
    gaps = [d - e for e, d in zip(entries, need, strict=True)]
    sums = list(accumulate(gaps, initial=0))
    value, i, j = max((sums[b] - sums[a], a, b) for b in range(len(sums)) for a in range(b + 1))
    return max(sums), value, i, j


def summary(dates, entries, need):
    check(len(dates) == len(need), "Missing date")
    opening, capacity, i, j = reserves(entries, need)
    return {
        "opening": ceil(opening),
        "required_capacity": ceil(capacity),
        "binding_months": [dates[i], dates[j - 1]] if capacity else [],
        "no_carry_gap": ceil(sum(max(0, d - e) for e, d in zip(entries, need, strict=True))),
    }


def missed_run(entries):
    """Longest zero block, selecting the first in a tie. Indices are half open."""
    check(entries and min(entries) >= 0, "Invalid series")
    a = b = j = 0
    for i, v in enumerate(entries, 1):
        if v:
            j = i
        if i - j > b - a:
            a, b = j, i
    return a, b


def flexible_floor(n, gap, mass, radius):
    """Smallest use within 'gap' periods at fixed total and a symmetric band.

    Need must fit the lower bound in those months and cannot be deferred
    beyond the upper bound in all others. Flat allocations inside and outside
    attain the larger bound.
    """
    check(0 < gap <= n and 0 <= radius <= 1 and mass > 0, "Invalid use band")
    unit = Fraction(mass, n)
    return max(gap * (1 - radius) * unit, mass - (n - gap) * (1 + radius) * unit)


def at_rate(dates, entries, target):
    need = [Fraction(target, 12)] * 12
    res = summary(dates, entries, need)
    return {"annual": sum(entries), "months_with_entries": sum(v > 0 for v in entries), **res}


def change(world, china):
    """Exactly one pair of periods, retaining all years, even those with gains."""
    n = len(world) // 2
    check(
        n > 0
        and len(world) == len(china) == 2 * n
        and all(0 <= c <= a for a, c in zip(world, china, strict=True)),
        "Country outside total",
    )

    def diff(v):
        return [v[j + n] - v[j] for j in range(n)]

    w, c = diff(world), diff(china)
    return {
        "all": sum(w),
        "China": sum(c),
        "other": sum(w) - sum(c),
        "months_China_down": sum(x < 0 for x in c),
        "months_China_down_with_offset": sum(x < 0 <= y for x, y in zip(c, w, strict=True)),
    }


def comparison(dates, world, china):
    """Twelve months against the preceding twelve. Predecessor is a stress only."""
    check(len(world) == 24 and len(dates) == 12, "Expected two complete years")
    result = change(world, china)
    demand = world[:12]
    actual = world[12:]
    without = [a - c for a, c in zip(actual, china[12:], strict=True)]
    check(sum(demand) > 0, "No comparison flows")
    result["if_prior_months"] = summary(dates, actual, demand)
    result["if_prior_months_no_China"] = summary(dates, without, demand)
    result["if_ten_pct_less_no_China"] = summary(
        dates, without, [d * Fraction(9, 10) for d in demand]
    )
    result["if_no_China_annual_change"] = sum(without) - sum(demand)
    return result
