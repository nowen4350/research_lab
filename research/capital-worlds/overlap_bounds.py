"""Sharp bounds for allocating a fixed total under individual capacities.

For a fixed match threshold t, min(t, x) is the cheaper of two charges.
Choose a set with flat charges and fill those bins first. Search over these
choices. The verifier follows the partition, checking one price at each leaf.
"""

from dataclasses import dataclass
from fractions import Fraction as Q
from typing import NamedTuple, Self


class Bin(NamedTuple):
    name: str
    threshold: Q
    capacity: Q


@dataclass(frozen=True)
class Branch:
    name: str
    flat: Self | Q
    linear: Self | Q


def lower(bins, budget):
    """Return optimal cost, flat set and a proof tree, all in rational units."""
    if not 0 <= budget <= sum(x.capacity for x in bins):
        raise ValueError("Infeasible total")
    if any(min(x.threshold, x.capacity) < 0 for x in bins) or len({x.name for x in bins}) != len(
        bins
    ):
        raise ValueError("Invalid bin")
    order = sorted(
        (x for x in bins if x.threshold < x.capacity),
        key=lambda x: (x.threshold / x.capacity, x.name),
    )
    best = budget
    selected = []

    def visit(items, remaining, paid, taken):
        nonlocal best, selected
        if paid >= best:
            return Q(0)
        if not remaining:
            best = paid
            selected = taken
            return Q(0)
        left = remaining
        cost = paid
        j = 0
        for item in items:
            if item.capacity > left:
                break
            j += 1
            left -= item.capacity
            cost += item.threshold
        else:
            value = cost + left
            if value < best:
                best = value
                selected = taken + [x.name for x in items]
            return Q(1)
        t, k = item.threshold, item.capacity
        price = Q(t, k)
        if cost + min(left, t) < best:
            best = cost + min(left, t)
            selected = taken + [x.name for x in items[: j + int(t <= left)]]
        if cost + left * price >= best:
            return price
        rest = items[:j] + items[j + 1 :]
        a = visit(rest, max(0, remaining - k), paid + t, taken + [item.name])
        b = visit(rest, remaining, paid, taken)
        return Branch(item.name, a, b)

    tree = visit(order, budget, Q(0), [])
    return best, set(selected), tree


def verify(bins, budget, cost, flat, tree):
    """Independent of the optimizer's ordering. Check upper witness and every lower bound."""
    data = {x.name: x for x in bins}
    if len(data) != len(bins) or not flat <= data.keys():
        raise ValueError("Unknown position")
    if not 0 <= budget <= sum(v.capacity for v in bins) or any(
        min(v.threshold, v.capacity) < 0 for v in bins
    ):
        raise ValueError("Infeasible bins")
    # Construct an amount at every market and calculate actual overlap.
    left = budget
    actual = Q(0)
    for name in sorted(data, key=lambda d: (d not in flat, d)):
        value = min(left, data[name].capacity)
        left -= value
        actual += min(value, data[name].threshold)
    if left or actual != cost:
        raise ValueError("Plan does not attain cost")

    def branch(node, fixed, rejected):
        if isinstance(node, Branch):
            k = node.name
            if k not in data or k in fixed or k in rejected:
                raise ValueError("Invalid partition")
            return branch(node.flat, fixed | {k}, rejected) + branch(
                node.linear, fixed, rejected | {k}
            )
        rate = node
        if not isinstance(rate, Q) or not 0 <= rate <= 1:
            raise ValueError("Invalid price")
        bound = rate * budget
        for key, (name, t, k) in data.items():
            if key in rejected:
                continue
            price = t - rate * k
            if name in fixed or price < 0:
                bound += price
        if bound < cost:
            raise ValueError("Insufficient lower bound")
        return 1

    return branch(tree, set(), set())
