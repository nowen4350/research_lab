"""Allow the monthly chance of leaving construction to change for every active cohort."""

from itertools import pairwise
from math import fsum, isfinite


def transition(weights):
    """One-month conditional survival by age. Age zero is the start month."""
    if not weights or min(weights) < 1 or any(not isfinite(w) or w < 0 for w in weights.values()):
        raise ValueError("Need nonnegative weights on positive delays")
    if abs(fsum(weights.values()) - 1) > 1e-9:
        raise ValueError("Weights must sum to one")
    remaining = [fsum(w for d, w in weights.items() if d > age) for age in range(max(weights))]
    return [1.0] + [y / x if x else 0 for x, y in pairwise(remaining)]


def simulate(starts, survival, exponents):
    """Follow GW in progress at each age. Starts and completions occur within each month."""
    previous = []
    inventory, flow = [], []
    for start, rate in zip(starts, exponents, strict=True):
        if not isfinite(rate) or rate <= 0 or not isfinite(start) or start < 0:
            raise ValueError("Invalid rate or monthly input")
        # The final age exits in full. No start can open in its own month.
        current = [start] + [
            mw * survival[age] ** rate
            for age, mw in enumerate(previous[: len(survival) - 1], start=1)
        ]
        inventory.append(fsum(current))
        flow.append(fsum(previous) - fsum(current[1:]))
        previous = current
    return inventory, flow


def root(decreasing, target):
    """Find a positive exponent for a monotonically decreasing stock."""
    low, high = 0.001, 16
    if not decreasing(high) < target < decreasing(low):
        raise ValueError("Target outside the range of completion rates")
    for _ in range(48):
        mid = (low + high) / 2
        if decreasing(mid) > target:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def scenarios(starts, weights, old_cut, new_cut, stock, year_start, goal):
    """Fit the change between snapshots, hold through December, vary the following year."""
    survival = transition(weights)
    end = year_start + 12
    if not old_cut < new_cut <= year_start or len(starts) != end:
        raise ValueError("Need two ordered snapshots and a full forecast year")

    def paths(rate, future):
        rates = [1] * old_cut + [rate] * (year_start - old_cut) + [future] * 12
        return simulate(starts, survival, rates)

    rate = root(lambda r: paths(r, 1)[0][new_cut - 1], stock)
    # Since January's starting stock and all starts are fixed, the goal is an ending stock.
    stocks, persistent = paths(rate, rate)
    closing = stocks[year_start - 1] + fsum(starts[year_start:]) - goal
    required = root(lambda r: paths(rate, r)[0][-1], closing)
    return {
        "persistent": (rate, persistent),
        "recovery": (1.0, paths(rate, 1)[1]),
        "target": (required, paths(rate, required)[1]),
    }
