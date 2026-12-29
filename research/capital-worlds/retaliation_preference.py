"""Exact trade-offs between two public proxies on a known feasible menu."""

from collections import Counter
from fractions import Fraction as F
from functools import cache

from retaliation_preference_plan import verify

GRID = 10**8
LEVELS = {"loss": F(0), "half": F(1, 2), "joint": F(1)}


def regret(lines):
    """Minimize the upper envelope of alternatives minus actual, including zero.

    Each tuple contains advantages at weights zero and one. Sorting by slope
    and dropping dominated segments makes this linear after sorting.
    """
    intercepts = {F(0): F(0)}
    for x, y in lines:
        slope = y - x
        intercepts[slope] = max(x, intercepts.get(slope, x))
    hull = []
    for m, b in sorted(intercepts.items()):
        while hull:
            left, m0, b0 = hull[-1]
            crossing = F(b0 - b, m - m0)
            if left is None or crossing > left:
                break
            hull.pop()
        hull.append((crossing if hull else None, m, b))
    values = [(m * x + b, x) for x, m, b in hull if x is not None and 0 < x < 1]
    for endpoint in (F(0), F(1)):
        values.append((max(m * endpoint + b for m, b in intercepts.items()), endpoint))
    return min(values)


def fewest(lines):
    """Sweep crossings with zero. At a simultaneous tie neither side wins."""
    falling, rising = Counter(), Counter()
    current = sum(x > 0 for x, y in lines)
    best = current
    for x, y in lines:
        if x > 0 >= y:
            falling[F(x, x - y)] += 1
        if x <= 0 < y:
            rising[F(x, x - y)] += 1
    for a in sorted(falling.keys() | rising.keys()):
        current -= falling[a]
        best = min(best, current)
        current += rising[a]
    if current != sum(y > 0 for x, y in lines):
        raise ValueError("Wrong crossing count")
    return best


def exclusions(sets):
    """Minimum whole-family bans. Every ban must hit a family in the first set
    or that basket survives. Recurse over all such choices, dropping supersets.
    """
    distinct = {frozenset(s) for s in sets}
    if frozenset() in distinct:
        raise ValueError("An alternative needs an omitted family")
    minimal = []
    for s in sorted(distinct, key=lambda g: (len(g), sorted(g))):
        if not any(t <= s for t in minimal):
            minimal.append(s)

    @cache
    def solve(groups):
        if not groups:
            return 0
        return 1 + min(solve(tuple(s for s in groups if f not in s)) for f in groups[0])

    return solve(tuple(minimal))


def rounded(x):
    return round(float(x), 8)


def optimum(lines):
    value, weight = regret(lines)
    if value < 0 or not 0 <= weight <= 1:
        raise ValueError("Invalid trade-off")
    return dict(min_bps=rounded(10000 * value), first_weight=rounded(weight), exact=value == 0)


def compare(lines, added):
    if len(lines) != len(added) or not lines:
        raise ValueError("Missing alternatives")

    def blockers(mask):
        sets = [s for yes, s in zip(mask, added, strict=True) if yes]
        return dict(better=len(sets), exclude=exclusions(sets))

    out = optimum(lines)
    out["fewest"] = fewest(lines)
    out["both"] = blockers(x > 0 and y > 0 for x, y in lines)
    out["fixed"] = {}
    for name, a in LEVELS.items():
        gains = [(1 - a) * x + a * y for x, y in lines]
        out["fixed"][name] = {
            **blockers(g > 0 for g in gains),
            "bps": rounded(10000 * max(F(0), *gains)),
        }
    if (out["fewest"] == 0) != out["exact"]:
        raise ValueError("Inconsistent score ordering")
    return out


def objectives(inputs, actual, choices):
    if len(set(actual)) != len(actual) or not actual:
        raise ValueError("Invalid basket")
    if not choices:
        return {"n": 0}

    def totals(bucket):
        bill = x = y = 0
        for k in bucket:
            b, p, q = inputs[k]
            if not b > 0 or not (0 <= p <= GRID and 0 <= q <= GRID):
                raise ValueError("Invalid inputs")
            bill += b
            x += b * p * GRID
            y += b * p * q
        return bill, (x, y)

    B, initial = totals(actual)
    kept = {k[:4] for k in actual}
    additions = []
    shares, amounts, changed = [], [], []
    for ids in choices:
        new = {k[:4] for k in set(ids) - set(actual)}
        if len(set(ids)) != len(ids) or len(ids) != len(actual) or not new or kept & new:
            raise ValueError("Invalid family swap")
        b, end = totals(ids)
        change = sum(inputs[k][0] for k in set(ids) ^ set(actual))
        pairs = list(zip(end, initial, strict=True))
        shares.append(tuple(F(u * B - v * b, B * b * GRID**2) for u, v in pairs))
        amounts.append(tuple(F(u - v, B * GRID**2) for u, v in pairs))
        changed.append(tuple(F(u - v, change * GRID**2) for u, v in pairs))
        additions.append(new)
    return {
        "n": len(choices),
        "families": len(set.union(*additions)),
        "share": compare(shares, additions),
        "amount": compare(amounts, additions),
        "per_changed_dollar": optimum(changed),
    }


def report(records, maps):
    return {
        key: {scope: objectives(inputs, actual, choices) for scope, choices in options.items()}
        for key, (inputs, actual, options) in verify(records, maps).items()
    }
