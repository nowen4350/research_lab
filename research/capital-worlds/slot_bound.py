"""Decision-time regret for a menu of options on one contested opportunity.

For a public signal, condition on a SINGLE joint law for the hidden responses.
The rival's no-access counterfactual, and hence bid, must not change across
the menu. All fees and contributions use one transferable unit.
"""

from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
from typing import NamedTuple, Protocol, Self


class Peak(NamedTuple):
    gap: Fraction
    weights: dict[str, Fraction]


def peak(points):
    """Maximize positive(E x) - positive(E y) over all joint laws.

    A common null outcome permits zero. On each side of E y = 0 the
    objective is convex. Test atoms and where simplex edges cross E y = 0.
    x,y are alternative and chosen values net of the SAME opposing value.
    """
    if (0, 0) not in points.values():
        raise ValueError("Include the joint failure (zero gain and zero opposing value)")
    best = max(
        (Peak(max(0, x) - max(0, y), {h: Fraction(1)}) for h, (x, y) in points.items()),
        key=lambda p: p.gap,
    )
    for (h, (x, y)), (k, (u, v)) in combinations(points.items(), 2):
        if y * v < 0:
            p = Fraction(v, v - y)
            gap = p * x + (1 - p) * u
            if gap > best.gap:
                best = Peak(gap, {h: p, k: 1 - p})
    return best


def supporting_weight(points, gap):
    """Find one dual weight for all hidden outcomes of this signal, or fail."""
    lo, hi = Fraction(0), Fraction(1)
    for x, y in points.values():
        # x - theta * y <= gap
        if y > 0:
            lo = max(lo, Fraction(x - gap, y))
        elif y < 0:
            hi = min(hi, Fraction(x - gap, y))
        elif x > gap:
            raise ValueError("Unbounded by proposed gap")
    if lo > hi or gap < 0:
        raise ValueError("No common supporting weight")
    return lo


class Witness(NamedTuple):
    regret: Fraction
    alternative: int
    signal: str
    weights: dict[str, Fraction]


class Continuation(Protocol):
    """A hashable key with an upper bound, two lower bounds and optional ordering.

    Equal keys share a value across hidden rows. A true no_later answer
    certifies a weakly higher value. The last resort is an exact valuation.
    """

    def ceiling(self) -> int | Fraction: ...
    def floor(self, prefix: bool) -> int | Fraction: ...
    def no_later(self, other: Self) -> bool: ...
    def value(self) -> int | Fraction: ...


class Row(NamedTuple):
    gains: tuple
    rival: Continuation


def switches(groups, fees, opposing):
    """Worst gain from each switch BEFORE the public signal. Sup over its laws = max."""
    if not groups or not fees or any(type(f) not in (int, Fraction) or f < 0 for f in fees):
        raise ValueError("Empty decision or invalid fees")
    actions = range(len(fees))
    results = []
    for chosen in actions:
        options = [[] for _ in actions]
        for signal, rows in groups.items():
            if any(len(r.gains) != len(fees) for r in rows.values()):
                raise ValueError("Menu changed at a hidden outcome")
            for other in actions:
                pts = {
                    h: (r.gains[other] - opposing[r.rival], r.gains[chosen] - opposing[r.rival])
                    for h, r in rows.items()
                }
                gap, law = peak(pts)
                supporting_weight(pts, gap)
                diff = gap + fees[chosen] - fees[other]
                options[other].append(Witness(diff, other, signal, law))
        results.append(tuple(max(xs, key=lambda w: w.regret) for xs in options))
    return tuple(results)


def score(groups, fees, opposing):
    return tuple(max(xs, key=lambda w: w.regret) for xs in switches(groups, fees, opposing))


def compile_rows(book, dispatch):
    return {
        s: {h: Row(leaf.values(dispatch), leaf.rival) for h, leaf in group.items()}
        for s, group in book.items()
    }


@dataclass(frozen=True)
class Step:
    lower: tuple
    upper: tuple
    contenders: tuple
    query: tuple


class Certificate(NamedTuple):
    trace: list[Step]
    floors: dict
    ceilings: dict


def refine(groups, fees, *, budget=None, ordered=True):
    """Bound the rest of the market, then ask only about an active witness.

    Each local gross value is exact. Raising the opposing bid can only reduce
    the POSITIVE part of a paired improvement. Failure secures zero, so high
    bids give lower regret bounds and low bids give upper ones. No
    independence, or simultaneous attainability of all endpoints, is needed.
    """
    if budget is not None and (type(budget) is not int or budget < 0):
        raise ValueError("Query budget must be a nonnegative integer")
    rivals = {r.rival for rows in groups.values() for r in rows.values()}
    low = dict.fromkeys(rivals, 0)
    high = {r: r.ceiling() for r in rivals}
    if any(type(x) not in (int, Fraction) or x < 0 for x in high.values()):
        raise ValueError("Invalid continuation ceiling")
    depth = dict.fromkeys(rivals, 0)
    trace = []
    while True:
        lb = tuple(w.regret for w in score(groups, fees, high))
        upper = score(groups, fees, low)
        ub = tuple(w.regret for w in upper)
        possible = tuple(i for i, x in enumerate(lb) if x <= min(ub))
        open_actions = [i for i in possible if lb[i] < ub[i]]
        if len(possible) == 1 or not open_actions or len(trace) == budget:
            trace.append(Step(lb, ub, possible, ()))
            return Certificate(trace, low, high)
        i = min(open_actions, key=lambda j: (lb[j], -ub[j]))
        _, alt, s, weights = upper[i]
        rows = groups[s]
        h = max(weights, key=lambda k: weights[k] * (high[rows[k].rival] - low[rows[k].rival]))
        rival = rows[h].rival
        if low[rival] == high[rival]:
            raise AssertionError("An exact witness would also bind below")
        level = depth[rival]
        reply = rival.floor(prefix=bool(level)) if level < 2 else rival.value()
        if type(reply) not in (int, Fraction) or not 0 <= reply <= high[rival]:
            raise ValueError("Invalid continuation reply")
        low[rival] = max(low[rival], reply)
        if level == 2:
            high[rival] = reply
        if ordered:
            for r in rivals:
                if r.no_later(rival):
                    low[r] = max(low[r], low[rival])
                if rival.no_later(r):
                    high[r] = min(high[r], high[rival])
        if any(not 0 <= low[r] <= high[r] for r in rivals):
            raise ValueError("Inconsistent continuation bounds")
        depth[rival] += 1
        trace.append(Step(lb, ub, possible, (i, alt, s, h, level + 1, low[rival], high[rival])))
