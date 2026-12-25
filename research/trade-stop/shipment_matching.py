"""Time bounds for two reported series. Matching is hypothetical.

With common delay limits, use older supplies first. Independently certify
each computed maximum with a cover of all allowable shipment pairs.
"""

from collections import Counter


def check(sales, receipts, low, high, flow, offers, targets):
    """Compare a feasible assignment with the cost of an edge cover by vertices."""
    given, taken = Counter(), Counter()
    for (i, j), n in flow.items():
        if i not in sales or j not in receipts or not low <= j - i <= high:
            raise ValueError("Outside the shipping interval")
        if type(n) is not int or n < 0:
            raise ValueError("Use counts")
        given[i] += n
        taken[j] += n
    if any(given[i] > n for i, n in sales.items()) or any(
        taken[j] > n for j, n in receipts.items()
    ):
        raise ValueError("Flow exceeds a shipment or receipt")
    if not offers <= sales.keys() or not targets <= receipts.keys():
        raise ValueError("Unknown month")
    if any(low <= j - i <= high for i in sales.keys() - offers for j in receipts.keys() - targets):
        raise ValueError("Missing edge in the cover")
    cap = sum(sales[i] for i in offers) + sum(receipts[j] for j in targets)
    if cap != sum(taken.values()):
        raise ArithmeticError("The cover and flow disagree")
    return cap


def assign(sales, receipts, low, high):
    if not sales or not receipts or not 0 <= low <= high:
        raise ValueError("Need two series and ordered lags")
    if any(type(v) is not int or v < 0 for rows in (sales, receipts) for v in rows.values()):
        raise ValueError("Invalid quantity")
    unused = dict(sales)
    flow = {}
    missing = set()
    for j, demand in sorted(receipts.items()):
        for i in sorted(sales):
            if low <= j - i <= high and demand and unused[i]:
                placed = min(unused[i], demand)
                flow[i, j] = placed
                unused[i] -= placed
                demand -= placed
        if demand:
            missing.add(j)

    # Any sale that could fill a short month must be fully used.
    # Include all months those sales already supply, to avoid counting them twice.
    while True:
        used = {i for i in sales if any(low <= j - i <= high for j in missing)}
        more = {j for i, j in flow if i in used} - missing
        if not more:
            break
        missing |= more
    bound = check(sales, receipts, low, high, flow, used, receipts.keys() - missing)
    return bound, used, missing


def compare(sales, receipts, low, high):
    target, offered, blocked = assign(sales, receipts, low, high)

    def cap(permille):
        trial = {i: x * permille // 1000 for i, x in sales.items()}
        return assign(trial, receipts, low, high)[0]

    lo, hi = -1, 1000
    while hi > lo + 1:
        mid = (lo + hi) // 2
        if cap(mid) == target:
            hi = mid
        else:
            lo = mid
    total = sum(receipts.values())
    return {
        "required": total,
        "most_compatible": target,
        "minimum_uncovered": total - target,
        "maximum_pct": round(100 * target / total, 4) if total else None,
        "critical_sales": sum(sales[i] for i in offered),
        "critical_receipts": sum(receipts[j] for j in blocked),
        "minimum_permille_cap_for_this_max": hi,
        "covered_at_half": cap(500),
    }
