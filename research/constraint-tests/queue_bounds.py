"""Independent bounds on any schedule. See JobQueue.window_bound and loop_bound."""

from collections.abc import Sequence


def strongest(trace: Sequence[int], work: int, rate: int, store: int, room: int) -> dict:
    """Maximize the unmet obligation over all within-year intervals and whole loops.

    Two values per prefix, ending with a rate flag or energy flag. Carry the first
    slot and coefficients too. A full loop must start and end with the same flag.
    A window can start anywhere but must end with the rate flag.
    """
    if not trace or min(min(trace), work, rate, store, room) < 0:
        raise ValueError("Nonnegative parameters and a nonempty year required")
    zero = (0, 0, 0, 0, 0)
    best = None
    for initial in (None, 0, 1):
        left = zero if initial != 1 else None
        right = zero if initial != 0 else None
        for end, g in enumerate(trace, 1):
            # Score, start, rate hours, supply counted, draws.
            if left is not None:
                v, i, h, p, k = left
                by_rate = (v + work - rate, i, h + 1, p, k)
            if right is not None:
                v, i, h, p, k = right
                by_energy = (v + work - g, i, h, p + g, k)
                by_store = (v + work - g - store, i, h, p + g, k + 1)
            if left is None:
                left, right = by_store, by_energy
            elif right is None:
                left = right = by_rate
            else:
                left, right = max(by_rate, by_store), max(by_rate, by_energy)
            if initial is None:
                restart = (0, end, 0, 0, 0)
                left, right = max(restart, left), max(restart, right)
                candidate = (left[0] - room, end, False, *left[1:])
                if best is None or candidate > best:
                    best = candidate
        if initial is not None:
            row = right if initial else left
            candidate = (row[0], len(trace), True, *row[1:])
            if best is None or candidate > best:
                best = candidate
    excess, stop, loop, start, hours, supply, draws = best
    due = (stop - start) * work - (0 if loop else room)
    if excess != due - hours * rate - supply - draws * store:
        raise ValueError("inconsistent lower bound")
    return dict(
        loop=loop,
        start=start,
        stop=stop,
        rate_hours=hours,
        generation_kwh=supply,
        draws=draws,
        excess_kwh=excess,
    )
