"""Washington's first decision. Only continuation costs enter this module."""

import math

MOVES = (0, 0.5, 1)
ERRORS = (0.001, 0.005, 0.01)


def interval(cost, *, error=0, outside=True):
    """All b supporting delay for every cost in a closed ±error box.

    Preserve inverted intervals as evidence of infeasibility. Removing the
    outside option removes precisely the lower bound.
    """
    a, d, f = cost
    if not all(math.isfinite(x) for x in (a, d, f, error)) or error < 0:
        raise ValueError("Invalid costs or error")
    return (2 * (d - a) + 4 * error if outside else -math.inf, 2 * (f - d) - 4 * error)


def classify(cost, error=0):
    """One common supporting b, strict rejection throughout, or unresolved."""
    low, high = interval(cost, error=error)
    if low <= high:
        return "support"
    a, d, f = cost
    if 2 * d > a + f + 4 * error:
        return "reject"
    return "unresolved"


def joint(costs):
    intervals = [interval(c) for c in costs]
    if not intervals:
        raise ValueError("No decisions")
    return max(a for a, _ in intervals), min(b for _, b in intervals)


def choose(cost, benefit, *, outside=True):
    """Direct maximization, keeping the lower move on ties."""
    options = MOVES if outside else MOVES[1:]
    return max(options, key=lambda u: u * benefit - cost[int(2 * u)])


def disagreement(first, second, *, outside=True):
    """Length of the set of gains with different best moves, ignoring ties."""
    cuts = set()
    for cost in (first, second):
        if outside:
            cuts.update(interval(cost))
            cuts.add(cost[2] - cost[0])
        else:
            cuts.add(interval(cost)[1])
    cuts = sorted(cuts)
    width = 0.0
    for a, b in zip(cuts[:-1], cuts[1:], strict=True):
        center = (a + b) / 2
        if choose(first, center, outside=outside) != choose(second, center, outside=outside):
            width += b - a
    return width


def reallocate(costs):
    """Minimum loss at exactly the original total pressure, in half units.

    Each step extends every attainable total with one of three moves. Return
    savings relative to uniform delay and how many moves of each kind change.
    On equal costs prefer fewer changes.
    """
    if not len(costs):
        raise ValueError("Empty menu")
    levels = [(0.0, 0)]
    for cost in costs:
        new = [(math.inf, 0)] * (len(levels) + 2)
        for j, (value, changes) in enumerate(levels):
            for k, loss in enumerate(cost):
                new[j + k] = min(new[j + k], (value + float(loss), changes + (k != 1)))
        levels = new
    minimum, changes = levels[len(costs)]
    return sum(float(c[1]) for c in costs) - minimum, changes // 2
