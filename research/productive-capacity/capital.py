"""Deadline and funding limits for one use of a reusable design."""

from itertools import accumulate


def check_counts(values):
    if any(not isinstance(x, int) or isinstance(x, bool) or x < 0 for x in values):
        raise ValueError("Expected nonnegative whole counts or money ticks")


def cuts(arrivals, slots):
    """One upper bound per date, including both endpoints."""
    arrivals, slots = tuple(arrivals), tuple(slots)
    check_counts(arrivals)
    check_counts(slots)
    total = sum(slots)
    return tuple(
        a + total - c
        for a, c in zip(accumulate(arrivals, initial=0), accumulate(slots, initial=0), strict=True)
    )


def capacity(arrivals, slots, *, kits, budget, setup, price):
    """Maximal accepted output. No bill if the plant does not start."""
    check_counts((kits, budget, setup, price))
    physical = min(kits, min(cuts(arrivals, slots)))
    if budget < setup:
        return 0
    return min(physical, (budget - setup) // price) if price else physical


def gain(old, new, available):
    check_counts((old, new, available))
    if old > new:
        raise ValueError("Expected a nondecreasing funding limit and nonnegative capacity")
    return min(new, available) - min(old, available)


def expanded(arrivals, slots, extra, *, kits, budget, setup, price, charge):
    """Compare declining an expansion and paying for its dated slots."""
    arrivals, slots, extra = tuple(arrivals), tuple(slots), tuple(extra)
    check_counts((charge, *extra))
    base = capacity(arrivals, slots, kits=kits, budget=budget, setup=setup, price=price)
    more = tuple(s + x for s, x in zip(slots, extra, strict=True))
    project = capacity(arrivals, more, kits=kits, budget=budget, setup=setup + charge, price=price)
    return max(base, project)


if __name__ == "__main__":
    for slots, kits in [((11, 0), 12), ((0, 10), 10)]:
        for jobs in [(5, 5), (10, 0)]:
            counts = [
                capacity(jobs, slots, kits=kits, budget=100, setup=fee, price=10) for fee in (60, 0)
            ]
            print(
                f"Slots {slots}, kits {kits}, arrivals {jobs}, cuts {cuts(jobs, slots)} · "
                f"{counts[0]} → {counts[1]} units"
            )
