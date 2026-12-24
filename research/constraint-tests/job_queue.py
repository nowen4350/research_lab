"""Work waiting and work waiting plus unused battery space, in common units."""

from collections.abc import Sequence

State = tuple[int, int]


def step(state: State, work: int, power: int, battery: int, rate: int) -> State:
    """Serve all available work up to rate. Store any remaining supply that fits."""
    waiting, gap = state
    by_rate = max(0, waiting + work - rate)
    by_energy = gap + work - power
    return max(by_rate, by_energy - battery), max(by_rate, by_energy)


def cycle(supply: Sequence[int], arrival: int, battery: int, rate: int) -> tuple[int, int] | None:
    """Least peak backlog on a repeatable trace and first binding slot (zero-based)."""
    if not supply or min(arrival, battery, rate, min(supply)) < 0:
        raise ValueError("Need a nonempty nonnegative trace and constraints")
    state = (0, 0)
    for _ in range(2):
        for g in supply:
            state = step(state, arrival, g, battery, rate)
    initial = state
    peak = first = 0
    for t, g in enumerate(supply):
        state = step(state, arrival, g, battery, rate)
        if state[0] > peak:
            peak, first = state[0], t
    if state != initial:
        return None
    return peak, first


def least_battery(
    supply: Sequence[int], arrival: int, room: int, rate: int, upper: int
) -> int | None:
    """Integer energy. A larger store can always mimic a smaller one."""
    if room < 0 or upper < 0:
        raise ValueError("Need nonnegative bounds")

    def ok(cap):
        result = cycle(supply, arrival, cap, rate)
        return result is not None and result[0] <= room

    if not ok(upper):
        return None
    low = -1
    while upper - low > 1:
        mid = (low + upper) // 2
        if ok(mid):
            upper = mid
        else:
            low = mid
    return upper
