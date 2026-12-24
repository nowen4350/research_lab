"""Check the two-state scheduler against explicit power and work allocations."""

import json
from itertools import product

import pytest
from job_queue import cycle, least_battery, step
from queue_power import HERE, verify


def reachable(states, g, a, e, p, limit):
    # All integer services. Allow gratuitous spills and idle time too.
    return {
        (left, b + a - work)
        for charge, b in states
        for work in range(min(b + a, charge + g, p) + 1)
        if b + a - work <= limit
        for left in range(min(e, charge + g - work) + 1)
    }


def feasible(supply, a, e, p, limit):
    for start in product(range(e + 1), range(limit + 1)):
        states = {start}
        for g in supply:
            states = reachable(states, g, a, e, p, limit)
        if start in states:
            return True
    return False


def test_every_small_cycle():
    checks = 0
    for n in range(1, 5):
        for trace in product(range(4), repeat=n):
            for e, a, p in product(range(3), (1, 2), range(1, 4)):
                result = cycle(trace, a, e, p)
                for room in range(3):
                    reference = feasible(trace, a, e, p, room)
                    assert reference == (result is not None and result[0] <= room)
                    checks += 1
    assert checks == 18360


def test_uneven_arrivals():
    checks = 0
    for jobs in product(range(3), repeat=3):
        for power in product(range(3), repeat=3):
            for e, p in product(range(3), range(1, 4)):
                states = {(0, 0)}
                current = (0, e)
                for a, g in zip(jobs, power, strict=True):
                    states = reachable(states, g, a, e, p, sum(jobs))
                    current = step(current, a, g, e, p)
                    b, d = current
                    assert (e + b - d, b) in states
                    assert b == min(v for _, v in states)
                    assert d == min(v + e - c for c, v in states)
                    checks += 1
    assert checks == 19683


def test_spill_and_service_limits():
    for r in range(5):
        assert least_battery([4, 0, 0, 0], 1, r, 2, 4) == max(2, 3 - r)
    # Unlimited waiting cannot cure annual drift.
    assert cycle([1, 1, 0], 1, 1000, 2) is None
    assert cycle([5, 0], 2, 1000, 1) is None
    assert least_battery([0, 4], 2, 2, 2, 1) is None
    assert cycle([0, 1], 0, 0, 0) == (0, 0)
    assert cycle([0, 2], 1, 0, 2) == (1, 0)
    for invalid in ([], [0, -1]):
        with pytest.raises(ValueError):
            cycle(invalid, 1, 1, 1)


def test_summary():
    view = json.loads((HERE / "queue-results.json").read_text())
    verify(view)
    view["limits"]["together"]["rates_mw"]["1397"]["store_kwh"][1] = 0
    with pytest.raises(ValueError):
        verify(view)


def test_all_window_flags():
    from queue_bounds import strongest

    # Explicitly enumerate every flag, window and complete loop in three slots.
    count = 0
    for g in product(range(3), repeat=3):
        for a, p, e, b in product((1, 2), range(1, 4), range(3), range(3)):
            result = strongest(g, a, p, e, b)
            candidates = []
            for f in product((0, 1), repeat=4):
                d = [a - (g[t] if f[t] else p) - e * f[t] * (1 - f[t + 1]) for t in range(3)]
                if f[0] == f[3]:
                    candidates.append(sum(d))
                for j in range(4):
                    if f[j] == 0:
                        candidates.extend(sum(d[i:j]) - b for i in range(j + 1))
            assert max(candidates) == result["excess_kwh"]
            count += 1
    assert count == 1458


def test_weekly_curve():
    from queue_curve import verify_curve

    view = json.loads((HERE / "week.json").read_text())
    verify_curve(view)
    view["individual"]["week"][3]["cut"]["rate_hours"] -= 1
    with pytest.raises(ValueError):
        verify_curve(view)
