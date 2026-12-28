"""Synthetic checks for the local kernel. Run this file to time a million encounters."""

from collections import Counter
from dataclasses import replace
from fractions import Fraction as F
from itertools import product
from random import Random

import pytest
from world_kernel import Context, Event, Kernel, conditional, point, probabilities, sample


# A shift sees a noisy alarm. A parts outage affects every crew on that shift.
def dispatch(shift, alarm):
    if not alarm:
        return point(None)
    return {"repair": 3, None: 1} if shift == "day" else {"repair": 1, None: 3}


def damage(context, action):
    if action == "repair":
        return point(False)
    return point(True) if context.state else {True: 1, False: 1}


CREWS = Kernel(
    observe=lambda c: {True: 2, False: 1} if c.state else {True: 1, False: 2},
    policy=dispatch,
    execute=lambda c, intent: point(None) if c.shock else {intent: 1, None: 1},
    transition=damage,
    report=lambda c, action, after: {after: 2, None: 1},
)


def test_every_path_against_independent_tickets():
    # Deliberately dependent initial damage, outage and assigned shift.
    cases = [
        Context(True, True, "day"),
        Context(True, False, "day"),
        Context(True, False, "day"),
        Context(False, False, "night"),
    ]
    counts = Counter()
    for c, sensor, crew, part, fault, log in product(
        cases, range(3), range(4), range(2), range(2), range(3)
    ):
        alarm = sensor < 1 + c.state
        sent = alarm and crew < (3 if c.agent == "day" else 1)
        fixed = sent and not c.shock and part == 0
        down = not fixed and (c.state or fault == 0)
        intended = "repair" if sent else None
        executed = "repair" if fixed else None
        report = None if log == 0 else down
        counts[Event(c, alarm, intended, executed, down, report)] += 1
    assert counts.total() == 576
    paths = list(CREWS.events(Counter(cases)))
    assert len(paths) == len(counts)
    assert dict(paths) == {event: F(n, 576) for event, n in counts.items()}
    assert sum(p for _, p in paths) == 1
    assert conditional(paths, lambda e: e.report)[None] == F(1, 3)
    assert conditional(paths, lambda e: e.context.state, given=lambda e: e.signal)[True] == F(6, 7)


def test_private_alarm_reverses_observed_success_difference():
    # High-risk sites signal much more often. Successful execution adds one
    # chance in five in BOTH strata. Half of attempts reach execution.
    prior = {Context(risk, None, "site"): 1 for risk in ("high", "low")}

    def success(c, action):
        wins = (1 if c.state == "high" else 4) + int(action == "help")
        return {True: wins, False: 5 - wins}

    model = Kernel(
        observe=lambda c: {True: 9, False: 1} if c.state == "high" else {True: 1, False: 9},
        policy=lambda agent, alarm: point("help" if alarm else None),
        execute=lambda c, intent: {intent: 1, None: 1},
        transition=success,
        report=lambda c, action, after: point(after),
    )

    def rate(kernel, given=None):
        return conditional(kernel.events(prior), lambda e: e.report, given=given)[True]

    assert rate(model, lambda e: e.intended == "help") == F(36, 100)
    assert rate(model, lambda e: e.intended is None) == F(74, 100)
    always = replace(model, policy=lambda agent, alarm: point("help"))
    never = replace(model, policy=lambda agent, alarm: point(None))
    assert rate(always) == F(3, 5)
    assert rate(never) == F(1, 2)
    assert rate(replace(always, execute=lambda c, intent: point(intent))) == F(7, 10)
    assert rate(model) == F(11, 20)


def test_keep_the_same_outage_across_two_local_updates():
    model = Kernel(
        observe=lambda c: point(None),
        policy=lambda agent, signal: point("order"),
        execute=lambda c, intent: point(None if c.shock else "filled"),
        transition=lambda c, action: point(c.state + (action == "filled")),
        report=lambda c, action, after: point(None),
    )
    prior = {Context(0, outage, "A"): 1 for outage in (True, False)}
    second = conditional(model.events(prior), lambda e: Context(e.after, e.context.shock, "B"))
    assert conditional(model.events(second), lambda e: e.after) == {0: F(1, 2), 2: F(1, 2)}
    redrawn = {Context(c.state, outage, "B"): 1 for c in second for outage in (True, False)}
    assert conditional(model.events(redrawn), lambda e: e.after) == {
        0: F(1, 4),
        1: F(1, 2),
        2: F(1, 4),
    }


def test_next_agent_can_act_only_on_the_handed_over_report():
    # An outage leaves every machine down, but one third of reports go missing.
    first = CREWS.events(point(Context(True, True, "day")))
    prior = conditional(first, lambda e: Context((e.after, e.report), e.context.shock, "inspector"))
    inspector = Kernel(
        observe=lambda c: point(c.state[1]),
        policy=lambda agent, seen: point("visit" if seen else None),
        execute=lambda c, intent: point(intent),
        transition=lambda c, action: point(c.state[0]),
        report=lambda c, action, after: point(action),
    )
    visits = conditional(inspector.events(prior), lambda e: e.executed)
    assert visits == {"visit": F(2, 3), None: F(1, 3)}
    leaked = replace(inspector, observe=lambda c: point(c.state[0]))
    assert conditional(leaked.events(prior), lambda e: e.executed) == {"visit": 1}


def test_silence_does_not_freeze_the_world_or_attempt_execution():
    def forbidden(*args):
        raise AssertionError("Reached an impossible branch")

    silent = replace(CREWS, observe=lambda c: {False: 1, True: 0}, execute=forbidden)
    events = list(silent.events(point(Context(False, False, "night"))))
    assert all(e.intended is e.executed is None for e, _ in events)
    assert conditional(events, lambda e: e.after)[True] == F(1, 2)
    with pytest.raises(ValueError, match="positive mass"):
        conditional(events, lambda e: e.after, given=lambda e: e.signal)


@pytest.mark.parametrize("row", [{}, {1: 0}, {1: 1, 2: -1}, {1: True}, {1: 0.5}])
def test_invalid_rows_in_both_modes(row):
    model = replace(CREWS, report=lambda *args: row)
    c = Context(True, False, "day")
    with pytest.raises(ValueError):
        list(model.events(point(c)))
    with pytest.raises(ValueError):
        model.draw(c, Random(42))


def test_fractional_tickets_include_tiny_tail_and_skip_zeros():
    class Last:
        def randrange(self, n):
            return n - 1

    rare = F(1, 10**40)
    row = {"never": 0, "usual": 1 - rare, "rare": rare}
    assert probabilities(row) == {"usual": 1 - rare, "rare": rare}
    assert sample(row, Last()) == "rare"


def test_each_ticket_decodes_to_the_same_law_as_enumeration():
    class Ticket:
        def __init__(self, index):
            self.index = index

        def randrange(self, n):
            assert n == 15
            return self.index

    row = {"a": F(1, 3), "b": 2, "c": 0, "d": F(1, 6)}
    counts = Counter(sample(row, Ticket(i)) for i in range(15))
    assert counts == {"a": 2, "b": 12, "d": 1}
    assert probabilities(counts) == probabilities(row)


def shifts(rounds):
    """Two crews alternate on 32 machines. Keep damage bits and aggregate counts only."""
    rng = Random(20261228)
    machines = [False] * 32
    counts = Counter()
    for turn in range(rounds):
        outage = sample({True: 1, False: 3}, rng)
        shift = ("day", "night")[turn % 2]
        for i, down in enumerate(machines):
            event = CREWS.draw(Context(down, outage, shift), rng)
            machines[i] = event.after
            counts[event.intended, event.executed, event.after, event.report] += 1
    return counts


def test_stream_counts_are_reusable_rows():
    counts = shifts(128)
    assert counts.total() == 4096
    assert len(counts) == 10
    assert all(not down for (_, fixed, down, _) in counts if fixed)
    assert probabilities(counts) == {k: F(n, 4096) for k, n in counts.items()}


if __name__ == "__main__":
    from time import perf_counter

    start = perf_counter()
    counts = shifts(31_250)
    elapsed = perf_counter() - start
    assert counts.total() == 1_000_000 and len(counts) == 10
    print(f"{counts.total()} transitions in {elapsed:.3f} s, {len(counts)} cells")
    attempts = sum(n for (intent, _, _, _), n in counts.items() if intent == "repair")
    repairs = sum(n for (_, action, _, _), n in counts.items() if action == "repair")
    no_attempt = counts.total() - attempts
    print(f"{no_attempt} no attempt, {attempts - repairs} failed attempts, {repairs} repaired")
    print("Down after shift", sum(n for (_, _, down, _), n in counts.items() if down))
    print("Missing reports", sum(n for (_, _, _, log), n in counts.items() if log is None))
