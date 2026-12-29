"""Independent rational bounds for pressure lotteries proposed by a numerical LP.

The lower bound comes from explicit balanced schedules with integer frequency
weights. For the upper bound use a coherent distribution over unknown games.
The best pure schedule against that distribution bounds every lottery.
"""

from fractions import Fraction

import numpy as np
from scipy.optimize import linear_sum_assignment

TICKS = 10**14


def exact_gains(costs):
    """One integer unit for every binary cost in this exercise."""
    numerators = [float(c).as_integer_ratio() for c in costs.flat]
    unit = max(d for n, d in numerators)
    exact = np.array([n * (unit // d) for n, d in numerators], dtype=object).reshape(costs.shape)
    return exact[..., 1, None] - exact[..., [0, 2]], unit


def schedules(slices):
    """Split a fractional assignment into whole balanced schedules.

    A matching fills exactly k slots on each side and n−2k unchanged slots.
    Take the smallest assigned mass and repeat. Only the resulting nonnegative
    integer frequencies need to pass verification, irrespective of LP residuals.
    """
    for k, weight, moves in slices:
        n = len(moves)
        slots = np.repeat([0, 1, 2], [k, k, n - 2 * k])
        cells = np.column_stack((moves, weight - moves.sum(axis=1)))
        while weight > 1e-12:
            rows, cols = linear_sum_assignment(cells[:, slots] <= 1e-14)
            assignment = slots[cols]
            amount = cells[rows, assignment].min()
            if amount <= 1e-14:
                break
            yield round(float(amount) * TICKS), assignment
            cells[rows, assignment] -= amount
            weight -= amount


def lower(gains, key, rule, plans, single):
    n = len(gains)
    totals = np.zeros((n, 2), dtype=object)
    denominator = 0
    for weight, actions in plans:
        count = np.bincount(actions, minlength=3)
        if (
            len(count) != 3
            or len(actions) != n
            or weight <= 0
            or count[0] != count[1]
            or (single and count[0] != 1)
        ):
            raise ValueError("Unbalanced or invalid lottery draw")
        for k in (0, 1):
            totals[actions == k, k] += int(weight)
        denominator += int(weight)
    if not denominator:
        raise ValueError("Empty lottery")
    value = (gains * totals[:, None, None, :]).sum(axis=3)
    if rule == "product":
        value = value.min(axis=2, keepdims=True)
    grouped = np.zeros((key.max() + 1, *value.shape[1:]), dtype=object)
    np.add.at(grouped, key, value)
    worst = grouped.min(axis=1)
    guaranteed = worst.sum(axis=0).min() if rule == "common" else worst.min(axis=1).sum()
    return Fraction(guaranteed, denominator)


def coherent(weights, key, rule):
    """Round to an admissible joint distribution, ignoring small infeasibilities.

    Under a common rule first draw the rule, then each family priority given
    the rule. With product rules first draw family priorities, then draw the
    rules conditional on the corresponding priority. Correlation is allowed.
    """
    raw = np.rint(weights * TICKS).astype(np.int64)
    result = np.empty(raw.shape, dtype=object)
    first = {}
    if rule == "common":
        # Each global scenario has one mass across all families. Compute the
        # rounded distribution once, assigning any residual to the largest.
        mass = np.maximum(0, raw[0].sum(axis=0))
        mass[mass.argmax()] += TICKS - mass.sum()
        if min(mass) < 0:
            raise ValueError("Invalid scenario mixture")
        for i, h in enumerate(key):
            j = first.setdefault(h, i)
            low = np.clip(raw[j, 0], 0, mass)
            result[i, 0] = low
            result[i, 1] = mass - low
        return result
    for i, h in enumerate(key):
        j = first.setdefault(h, i)
        by_product = rule == "product"
        marginal = raw[j, 0, :] if by_product else raw[j, :, 0]
        low = max(0, min(TICKS, int(marginal.sum())))
        for k, mass in enumerate((low, TICKS - low)):
            x = int(raw[i, k, 0] if by_product else raw[j, 0, k])
            x = max(0, min(mass, x))
            if by_product:
                result[i, k, :] = (x, mass - x)
            else:
                result[i, :, k] = (x, mass - x)
    return result


def upper(gains, key, rule, weights, single):
    """Maximize expected savings at exact balance, retaining the exchange count."""
    joint = coherent(weights, key, rule)
    pay = (gains * joint[..., None]).sum(axis=(1, 2))
    if single:
        best = max(a[0] + b[1] for i, a in enumerate(pay) for j, b in enumerate(pay) if i != j)
        return Fraction(best, TICKS), 1
    states = {0: (0, 0)}
    for remove, accelerate in pay:
        next_states = states.copy()
        for balance, (score, edits) in states.items():
            for shift, delta in ((-1, remove), (1, accelerate)):
                new = balance + shift
                pair = (score + delta, edits + 1)
                if new not in next_states or pair > next_states[new]:
                    next_states[new] = pair
        states = next_states
    value, edits = states[0]
    return Fraction(value, TICKS), edits // 2
