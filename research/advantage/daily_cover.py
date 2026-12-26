"""Lossless inventory, perishable orders and optional deliveries, in common units."""

from itertools import product


def missing(days, opening, capacity):
    """Use stock only after today's offer. Carry what still fits."""
    if not 0 <= opening <= capacity:
        raise ValueError("opening inventory must fit")
    stock, loss = opening, 0
    for supply, demand in days:
        balance = stock + supply - demand
        loss += max(0, -balance)
        stock = max(0, min(capacity, balance))
    return loss


def thresholds(days):
    """Inventory needed before each delivery. End the season owing nothing."""
    need = size = 0
    for supply, demand in reversed(days):
        need = max(0, demand + need - supply)
        size = max(size, need)
    return need, size


def cuts(days):
    """An independent check using cumulative net requirements, including time zero."""
    prefix = [0]
    for supply, demand in days:
        prefix.append(prefix[-1] + demand - supply)
    return max(prefix), max(v - u for i, u in enumerate(prefix) for v in prefix[i:])


def cover(days):
    if not days or any(type(x) is not int or x < 0 for pair in days for x in pair):
        raise ValueError("expected a nonempty integer calendar")
    initial, capacity = thresholds(days)
    total = sum(y for _, y in days)
    if cuts(days) != (initial, capacity) or missing(days, initial, capacity):
        raise AssertionError("inventory certificate")
    if initial and not missing(days, initial - 1, capacity):
        raise AssertionError("opening not tight")
    if capacity and not missing(days, capacity - 1, capacity - 1):
        raise AssertionError("tank not tight")
    loss = missing(days, 0, 0)
    if loss != sum(max(y - x, 0) for x, y in days) or missing(days, 0, total) != initial:
        raise AssertionError("loss at the storage extremes")
    return {
        "order": total,
        "available": sum(x for x, _ in days),
        "miss": loss,
        "failures": sum(x < y for x, y in days),
        "opening": initial,
        "capacity": capacity,
    }


def enumerate_short():
    """Minimize over every feasible pair of today’s service and next inventory.

    For each surviving stock level retain the least lost demand reaching it.
    This search may withhold available goods or discard them.
    """
    cases = choices = 0
    for days in product(tuple(product(range(3), repeat=2)), repeat=3):
        summary = cover(days)
        for cap in range(4):
            for initial in range(cap + 1):
                states = {initial: 0}
                for arrival, want in days:
                    fresh = {}
                    for stock, lost in states.items():
                        for used in range(min(want, stock + arrival) + 1):
                            for left in range(min(cap, stock + arrival - used) + 1):
                                choices += 1
                                n = lost + want - used
                                fresh[left] = min(fresh.get(left, n), n)
                    states = fresh
                possible = min(states.values())
                if possible != missing(days, initial, cap):
                    raise AssertionError("allocation")
                if (possible == 0) != (
                    summary["opening"] <= initial and summary["capacity"] <= cap
                ):
                    raise AssertionError("coverage")
                cases += 1
    return {"cases": cases, "choices": choices}
