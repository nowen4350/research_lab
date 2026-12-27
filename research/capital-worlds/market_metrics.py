"""Measures in current USD millions. Keep rational arithmetic through every comparison."""

from fractions import Fraction as Q
from typing import NamedTuple

from market_calls import choose, movement
from overlap_bounds import Bin, lower, verify


class Flow(NamedTuple):
    reported: Q | None
    final: Q
    balanced: Q
    method: str


def millions(x):
    return round(float(x), 6)


def ratio(x):
    return round(float(x), 9)


def usd(x):
    if (x * 10**6).denominator != 1:
        raise ValueError("Sub-dollar value")
    return int(x * 10**6)


def supported(cells, s, d):
    return any(cells.get(k) and cells[k].reported is not None for k in ((s, d, "X"), (d, s, "M")))


def market(cells, codes, x="US", y="CN", field="balanced"):
    """Return all covered pairs even if the market total is unavailable."""
    result = {}
    for d in codes - {x, y, "ROW"}:
        a, b = (cells.get((s, d, "X")) for s in (x, y))
        if a and b:
            u, c = getattr(a, field), getattr(b, field)
            if u is not None and c is not None and min(u, c) >= 0:
                result[d] = u, c
    return result


def denominator(cells, pairs):
    result = {}
    for d, (u, c) in pairs.items():
        cell = cells.get((d, "WL", "M"))
        if cell and cell.balanced > 0 and max(u, c) <= cell.balanced:
            result[d] = u, c, cell.balanced
    return result


def overlap(pairs):
    """Integer numerator for normalized overlap. A unit is one current USD, not a service."""
    u, c = (sum(v[i] for v in pairs.values()) for i in (0, 1))
    if min(u, c) <= 0:
        raise ValueError("Empty share vector")
    joint = sum(min(row[:2]) for row in pairs.values())
    scaled = sum(min(row[0] * c, row[1] * u) for row in pairs.values())
    variation = sum(abs(row[0] * c - row[1] * u) for row in pairs.values())
    if variation + 2 * scaled != 2 * u * c:
        raise ArithmeticError("Invalid overlap")
    return u, c, joint, scaled


def summarize(cells, pairs, x="US", y="CN", field="balanced"):
    u, c, joint, numerator = overlap(pairs)
    both = [d for d in pairs if supported(cells, x, d) and supported(cells, y, d)]
    weight = sum(min(pairs[d][:2]) for d in both)
    a, b = (getattr(cells[s, t, "X"], field) for s, t in ((x, y), (y, x)))
    ranks = sorted((min(row[:2]) for row in pairs.values()), reverse=True)
    scaled = numerator * 10**12
    if scaled.denominator != 1:
        raise ValueError("Noninteger product")
    return {
        "thirds": len(pairs),
        "matched_total_usd": [usd(v) for v in (u, c)],
        "overlap_usd": usd(joint),
        "share_numerator": int(scaled),
        "share": ratio(numerator / (u * c)),
        "direct_usd": [usd(a), usd(b)],
        "over_direct": ratio(joint / a) if a else None,
        "reports": [sum(supported(cells, s, d) for d in pairs) for s in (x, y)],
        "joint_reports": len(both),
        "report_overlap_usd": usd(weight),
        "joint_report_share": ratio(weight / joint) if joint else None,
        "top_five_share": ratio(sum(ranks[:5]) / joint) if joint else None,
    }


def remove_one(cells, pairs):
    a = cells["US", "CN", "X"].balanced
    losses = []
    for d in sorted(pairs):
        u, c, joint, w = overlap({t: v for t, v in pairs.items() if t != d})
        losses.append((joint / a, w / (u * c)))
    return {
        "n": len(losses),
        "ranges": [[ratio(min(v)), ratio(max(v))] for v in zip(*losses, strict=True)],
    }


def score(first, last, reverse=False):
    out = {}
    for d in first.keys() & last.keys():
        u, c, m = first[d]
        x, y, n = last[d]
        out[d] = movement((c, u, m), (y, x, n)) if reverse else movement(first[d], last[d])
    return out


def strategy(first, points, budget=10):
    pick = choose(first, budget)
    total = sum(points.values())
    oracle = sum(sorted(points.values(), reverse=True)[:budget])
    covered = [sum(points.get(d, 0) for d in ds) for ds in pick.values()]
    missing = [len(set(v) - points.keys()) for v in pick.values()]
    a, b = covered
    status = (
        "open"
        if (any(missing) or len(first) < budget or len(points) < 180 or total <= 0)
        else ("supported" if a > b else "failed")
    )
    return {
        "budget": budget,
        "paired": len(points),
        "positive": sum(v > 0 for v in points.values()),
        "common": len(set.intersection(*map(set, pick.values()))),
        "missing": missing,
        "total": millions(total),
        "overlap_sales_best": [millions(x) for x in (a, b, oracle)],
        "fractions": [ratio(x / total) for x in (a, b, oracle)] if total else None,
        "difference": millions(a - b),
        "call": status,
    }


def delete_one(first, points):
    """Remove from the eligible population and refill both lists."""
    results = [
        strategy(
            {s: x for s, x in first.items() if s != d}, {s: x for s, x in points.items() if s != d}
        )
        for d in sorted(first)
    ]
    values = [t["difference"] for t in results]
    return {
        "n": len(values),
        "range": [min(values), max(values)],
        "wins": sum(t["call"] == "supported" for t in results),
    }


def reallocation(base, locked, normalized, *, details=False):
    """Hold all US amounts, market totals and China's total fixed. Float the other suppliers."""
    if not locked <= base.keys() or any(u + c > d for u, c, d in base.values()):
        raise ValueError("Infeasible residual")
    u, c = (sum(x[i] for x in base.values()) for i in range(2))
    if min(u, c) <= 0:
        raise ValueError("Empty total")
    count = Q(c, u) if normalized else Q(1)
    scale = c if normalized else Q(1)
    # For normalized overlap a match saturates where c_j/C = u_j/U.
    threshold = {d: count * x[0] for d, x in base.items()}
    residual = {d: base[d][2] - base[d][0] for d in base.keys() - locked}
    fixed = {d: base[d][1] for d in locked}
    budget = c - sum(fixed.values())

    def objective(plan):
        if (
            sum(plan.values()) != c
            or not all(v == plan[d] for d, v in fixed.items())
            or not all(0 <= plan[d] <= r for d, r in residual.items())
        ):
            raise ValueError("Impossible reallocation")
        return sum(min(x, threshold[d]) for d, x in plan.items()) / scale

    high = fixed.copy()
    remain = budget
    for d in sorted(residual):
        high[d] = min(residual[d], threshold[d], remain)
        remain -= high[d]
    for d in sorted(residual):
        take = min(residual[d] - high[d], remain)
        high[d] += take
        remain -= take
    if remain:
        raise ValueError("Budget exceeds residual")
    fixed_part = sum(min(x, threshold[d]) for d, x in fixed.items())
    ceiling = fixed_part + min(budget, sum(min(r, threshold[d]) for d, r in residual.items()))
    if objective(high) != ceiling / scale:
        raise ArithmeticError("Sharp upper bound")
    bins = [Bin(d, threshold[d], residual[d]) for d in sorted(residual)]
    matched, active, proof = lower(bins, budget)
    leaves = verify(bins, budget, matched, active, proof)
    ends = (fixed_part + matched) / scale, ceiling / scale
    if details:
        return {"bounds": list(map(ratio, ends)), "leaves": leaves, "nodes": 2 * leaves - 1}
    return ends


def distance(base, locked, target):
    """Minimum moved share to hit a higher or lower overlap target, when room permits."""
    u, c, _, w = overlap(base)
    limit = {k: c * x / u for k, (x, _, _) in base.items()}
    start = {k: z for k, (_, z, _) in base.items()}
    capacity = {k: z - x for k, (x, _, z) in base.items()}
    movable = sorted(base.keys() - locked)
    gain = target - w / (u * c)
    move = abs(gain) * c
    rising = gain >= 0
    plan = start.copy()
    left = move
    for k in movable:
        if rising:
            take = min(left, max(0, start[k] - limit[k]))
        else:
            take = min(left, start[k] if start[k] <= limit[k] else 0)
        plan[k] -= take
        left -= take
    if left:
        return None
    left = move
    for k in movable:
        if rising:
            add = min(left, max(0, limit[k] - start[k]), capacity[k] - start[k])
        else:
            add = min(left, capacity[k] - start[k] if start[k] > limit[k] else 0)
        plan[k] += add
        left -= add
    if left:
        return None
    actual = sum(min(x, limit[d]) for d, x in plan.items()) / c
    tv = sum(abs(start[d] - x) for d, x in plan.items()) / (2 * c)
    if (
        tv != abs(gain)
        or sum(plan.values()) != c
        or actual != target
        or any(not 0 <= v <= capacity[d] for d, v in plan.items())
    ):
        raise ValueError("Transfer does not attain the lower bound")
    return {"target": ratio(target), "share_shift": ratio(tv), "millions": millions(move)}


def reversal(first, last, locked):
    """Study-specific stress. Check the conditions for a sharp two-threshold example."""
    a, b = map(set, choose(first).values())
    plus = a - b
    minus = b - a
    points = score(first, last)
    active = [d for d in minus if points[d] > 0]
    if len(active) != 1 or any(points[d] > 0 for d in plus):
        raise ValueError("No longer a one-market gap")
    (origin,) = active

    def needs(d):
        u, c, m = first[d]
        x, y, n = last[d]
        return u * n > x * m, c * n / m - y

    possible = [d for d in plus - locked if needs(d)[0]]
    dest = min(possible, key=lambda d: (needs(d)[1], d))
    tie = -needs(origin)[1]
    win = needs(dest)[1]
    if not (0 < tie < win and origin not in locked):
        raise ValueError("Changed threshold order")
    cash = sum(x[1] for x in last.values())

    # Whole-dollar witness just above the threshold. Offsetting flows are other suppliers.
    def trial(x):
        trial = last.copy()
        for d, sgn in [(origin, -1), (dest, 1)]:
            u, c, m = last[d]
            if not 0 <= c + sgn * x <= m - u:
                raise ValueError("Capacity")
            trial[d] = u, c + sgn * x, m
        val = score(first, trial)
        return sum(val[d] for d in plus) - sum(val[d] for d in minus)

    hurdle = win * 10**6
    witness = Q(int(hurdle) + 1, 10**6)
    if trial(tie) != 0 or trial(win) != 0 or trial(witness) <= 0:
        raise ValueError("Incorrect boundary")
    return {
        "contests": [len(plus), len(minus)],
        "possible": len(possible),
        "one_positive_sales_only": origin,
        "first_possible_overlap_only": dest,
        "tie": millions(tie),
        "strict_win_over": millions(win),
        "first_whole_dollar_win": usd(witness),
        "shares": [ratio(v / cash) for v in (tie, win)],
        "margin_after_205m": millions(trial(Q(205))),
        "proof": [[v.numerator, v.denominator] for v in (tie, win)],
    }
