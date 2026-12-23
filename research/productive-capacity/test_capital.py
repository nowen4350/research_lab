"""Cross-check the Lean model with all short schedules, including intentional idling."""

from itertools import accumulate, product

import pytest
from capital import capacity, cuts, expanded, gain
from worlds import Stage


def possible(arrivals, slots):
    """Enumerate daily releases, filtering by the jobs actually ready."""
    delivered = set()
    for schedule in product(*(range(c + 1) for c in slots)):
        waiting = 0
        for a, d in zip(arrivals, schedule, strict=True):
            waiting += a - d
            if waiting < 0:
                break
        else:
            delivered.add(sum(schedule))
    return delivered


def test_deadline_against_all_schedules_and_existing_queue():
    cases = 0
    for days in range(5):
        calendars = list(product(range(3), repeat=days))
        for jobs, slots in product(calendars, repeat=2):
            queue = Stage(None, 0)
            delivered = 0
            for a, c in zip(jobs, slots, strict=True):
                queue.slots = c
                delivered += queue.step(a)
            assert delivered == min(cuts(jobs, slots))
            assert possible(jobs, slots) == set(range(delivered + 1))
            cases += 1
    assert cases == 7381


def test_possible_orders_and_tight_dates():
    timelines = list(product(range(3), repeat=3))
    service = {a: [cuts(a, c) for c in timelines] for a in timelines}
    for a, b in product(timelines, repeat=2):
        pairs = list(zip(service[a], service[b], strict=True))
        earlier = all(x <= y for x, y in zip(accumulate(a), accumulate(b), strict=True))
        assert earlier == all(min(x) <= min(y) for x, y in pairs)
        if earlier:
            for x, y in pairs:
                assert (min(x) < min(y)) == all(
                    u < v for u, v in zip(x, y, strict=True) if u == min(x)
                )


def test_exact_budget_including_zero_prices():
    timelines = list(product(range(3), repeat=2))
    for a, c in product(timelines, repeat=2):
        ready = possible(a, c)
        for k, budget, setup, price in product(range(5), range(5), range(3), range(3)):
            paid = {q for q in ready if q <= k and (q == 0 or setup + price * q <= budget)}
            assert capacity(a, c, kits=k, budget=budget, setup=setup, price=price) == max(paid)


def test_reversals():
    for slots, k, expected in [((11, 0), 12, [4, 5, 4, 10]), ((0, 10), 10, [4, 10, 4, 10])]:
        assert [
            capacity(a, slots, kits=k, budget=100, setup=fee, price=10)
            for a in [(5, 5), (10, 0)]
            for fee in (60, 0)
        ] == expected
    # The setup bill can also fall with no output gain even when capacity is ample.
    assert [capacity((8,), (9,), kits=9, budget=20, setup=s, price=10) for s in [8, 2]] == [1, 1]


def test_order_and_identification():
    for a, b, x, y in product(range(8), repeat=4):
        if a > b:
            continue
        assert (gain(a, b, x) < gain(a, b, y)) == (a < b and x < y and a < y and x < b)
        possible_gains = {gain(a, b, k - x) for k in range(x, y + 1)}
        largest = min(b - a, max(0, y - x - a))
        assert possible_gains == (set(range(largest + 1)) if x <= y else set())
        assert {gain(a, b, k - x) for k in range(x, x + b + 1)} == set(range(b - a + 1))


def test_expansion_against_optional_project_schedules():
    calendars = list(product(range(2), repeat=2))
    cases = 0
    for jobs, slots, extra in product(calendars, repeat=3):
        added = tuple(s + x for s, x in zip(slots, extra, strict=True))
        baseline, project = possible(jobs, slots), possible(jobs, added)
        for k, b, f, p, z in product(range(3), range(5), range(3), range(3), range(3)):
            actual = expanded(jobs, slots, extra, kits=k, budget=b, setup=f, price=p, charge=z)
            choices = [
                q
                for quantities, cost in [(baseline, f), (project, f + z)]
                for q in quantities
                if q <= k and (q == 0 or cost + p * q <= b)
            ]
            assert actual == max(choices)
            cases += 1
    assert cases == 25920


def test_qualification_and_project_price():
    def options(n, slots, charge):
        return [
            expanded(
                (10, 0)[:n],
                (slots, 0)[:n],
                (0, 7)[:n],
                kits=10,
                budget=100,
                setup=f,
                price=10,
                charge=charge,
            )
            for f in [60, 0]
        ]

    for charge in range(202):
        assert options(1, 3, charge) == [3, 3]
        assert options(1, 8, charge) == [4, 8]
        low, high = options(2, 3, charge), options(2, 8, charge)
        assert low[0] <= high[0] and low[1] <= high[1]
        assert (low[1] - low[0] > high[1] - high[0]) == (1 <= charge <= 20)
    assert options(2, 3, 10) == [3, 9]
    assert options(2, 8, 10) == [4, 9]
    with pytest.raises(ValueError):
        options(1, 3, -1)


def test_bad_inputs():
    assert cuts(iter([5, 5]), iter([11, 0])) == (11, 5, 10)
    for invalid in [None, 1.0, "2", True]:
        with pytest.raises(ValueError):
            cuts([1], [invalid])
        with pytest.raises(ValueError):
            gain(0, 1, invalid)
    with pytest.raises(ValueError):
        cuts([1], [])
    with pytest.raises(ValueError):
        cuts([0], [-1])
    with pytest.raises(ValueError):
        capacity([], [], kits=0, budget=1, setup=-1, price=0)
    with pytest.raises(ValueError):
        gain(2, 1, 1)
