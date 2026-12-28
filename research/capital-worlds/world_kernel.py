"""Finite local encounters. Only the agent and its signal reach the policy."""

from collections import Counter
from collections.abc import Callable, Hashable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from fractions import Fraction
from math import lcm
from random import Random
from typing import NamedTuple

type Weight = int | Fraction
type Row[T] = Mapping[T, Weight]


class Context(NamedTuple):
    state: Hashable
    shock: Hashable
    agent: Hashable


class Event(NamedTuple):
    context: Context
    signal: Hashable
    intended: Hashable
    executed: Hashable
    after: Hashable
    report: Hashable


def point[T](value: T) -> dict[T, int]:
    """A deterministic row."""
    return {value: 1}


def _check(weight):
    if type(weight) not in (int, Fraction) or weight < 0:
        raise ValueError("Use nonnegative integer or Fraction weights")


def _total(row):
    total = 0
    for weight in row.values():
        _check(weight)
        total += weight
    if not total:
        raise ValueError("A row needs positive mass")
    return total


def _branches(row):
    total = _total(row)
    for value, weight in row.items():
        if weight:
            yield value, Fraction(weight, total)


def probabilities[T](row: Row[T]) -> dict[T, Fraction]:
    """Normalize relative weights or empirical counts. Omit impossible branches."""
    return dict(_branches(row))


def sample[T](row: Row[T], rng: Random) -> T:
    """Draw on an integer grid, including for weights below float precision."""
    total = _total(row)
    if len(row) == 1:
        return next(iter(row))
    if isinstance(total, Fraction):
        scale = lcm(*(w.denominator for w in row.values()))
        ticket = Fraction(rng.randrange(int(total * scale)), scale)
    else:
        ticket = rng.randrange(total)
    for value, weight in row.items():
        if ticket < weight:
            return value
        ticket -= weight
    raise AssertionError("Ticket outside row")


def conditional[T](
    events: Iterable[tuple[Event, Weight]],
    key: Callable[[Event], T],
    *,
    given: Callable[[Event], bool] | None = None,
) -> dict[T, Fraction]:
    """Project and pool paths, optionally conditioning on an event of positive mass."""
    counts = Counter()
    for event, weight in events:
        _check(weight)
        if weight and (given is None or given(event)):
            counts[key(event)] += weight
    return probabilities(counts)


@dataclass(frozen=True, slots=True)
class Kernel:
    """Each callback returns a row of relative weights over its possible outputs.

    None as intent means no attempt. Failed attempts have a non-None intent
    and execution None. The world still changes and produces a report in both cases.
    """

    observe: Callable[[Context], Row[Hashable]]
    policy: Callable[[Hashable, Hashable], Row[Hashable]]
    execute: Callable[[Context, Hashable], Row[Hashable]]
    transition: Callable[[Context, Hashable], Row[Hashable]]
    report: Callable[[Context, Hashable, Hashable], Row[Hashable]]

    def _paths(self, context, branch):
        for signal, p in branch(self.observe(context)):
            for intent, q in branch(self.policy(context.agent, signal)):
                actions = point(None) if intent is None else self.execute(context, intent)
                for action, r in branch(actions):
                    for after, s in branch(self.transition(context, action)):
                        for report, t in branch(self.report(context, action, after)):
                            event = Event(context, signal, intent, action, after, report)
                            yield event, p * q * r * s * t

    def events(self, prior: Row[Context]) -> Iterator[tuple[Event, Fraction]]:
        """Enumerate positive paths under a joint law of states, shocks and agents."""
        for context, mass in _branches(prior):
            for event, p in self._paths(context, _branches):
                yield event, mass * p

    def draw(self, context: Context, rng: Random) -> Event:
        """Sample one forward path in the supplied local state and shared shock."""

        def one(row):
            return ((sample(row, rng), 1),)

        return next(self._paths(context, one))[0]
