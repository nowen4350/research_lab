"""A market for information above ten annual procurement games. Values are exact."""

from dataclasses import dataclass
from fractions import Fraction as F
from functools import cache
from math import ceil, floor
from typing import NamedTuple

from bipeds import GOAL, PEAK

MILLION = 1_000_000
PEAK_M = PEAK // MILLION
GOAL_M = GOAL // MILLION


@dataclass(frozen=True)
class Rules:
    disclosed: bool
    renewal: F  # chance this contracting firm is the next incumbent, whatever today's deal
    ticks: int = 1  # price increments per unit
    accept_equal: bool = True
    prefer_trade: bool = False  # prefer larger offers when buyer payoffs tie
    bonus: int = 12
    value: int = 3
    cap: int = 5
    outside: tuple[int, int] = (1, 4)

    def __post_init__(self):
        if not isinstance(self.renewal, (int, F)) or not 0 <= self.renewal <= 1:
            raise ValueError("Use exact renewal probabilities")
        if self.ticks < 1 or self.cap < 0 or len(self.outside) != 2:
            raise ValueError("Need a price grid and two equally likely draws")


class Value(NamedTuple):
    buyer: F
    supplier: F  # incumbent's payoff until it exits
    fleet: F
    hit: F


class Bid(NamedTuple):
    price: F | None
    takes: tuple[bool, ...]
    outcome: Value


def mean(a, b):
    return Value(*(F(i + j, 2) for i, j in zip(a, b, strict=True)))


def tender(rules, yes, no, types):
    """One common bid per signal. Only the first tick attracting each type can win."""

    def cutoff(other):
        threshold = rules.ticks * (other + rules.renewal * (no.supplier - yes.supplier))
        return max(0, ceil(threshold) if rules.accept_equal else floor(threshold) + 1)

    minimum = [cutoff(other) for other in types]
    prices = {tick for tick in minimum if tick <= rules.ticks * rules.cap}

    def choice(tick):
        pay = F(tick, rules.ticks)
        takes = tuple(tick >= bound for bound in minimum)

        def result(accepted, other):
            nxt = yes if accepted else no
            return Value(
                nxt.buyer - (pay if accepted else 0),
                (pay if accepted else other) + rules.renewal * nxt.supplier,
                nxt.fleet,
                nxt.hit,
            )

        outcomes = [result(a, b) for a, b in zip(takes, types, strict=True)]
        return Bid(
            pay if tick >= 0 else None,
            takes,
            outcomes[0] if len(outcomes) == 1 else mean(*outcomes),
        )

    def rank(tick):
        bid = choice(tick)
        return (bid.outcome.buyer, tick if rules.prefer_trade else -tick, bid)

    return max(map(rank, {-1, *prices}))[2]


def solve(rules, seed, years=10, stock=0):
    """Return value plus complete policy at every physical state, including deviations."""
    if min(seed, stock, years) < 0 or years > 10:
        raise ValueError("Need nonnegative states within the ten-year service window")
    policy = {}

    @cache
    def play(left, last, total):
        if left == 0:
            hit = int(total >= GOAL_M)
            return Value(rules.bonus * hit, 0, total, hit)

        def cont(count):
            v = play(left - 1, count, total + count)
            return v._replace(buyer=v.buyer + rules.value * count)

        full = min(2 * last, PEAK_M)
        yes, no = cont(full), cont(max(0, full - 1))
        if rules.disclosed:
            bids = tuple(tender(rules, yes, no, (o,)) for o in rules.outside)
            result = mean(bids[0].outcome, bids[1].outcome)
        else:
            bids = (tender(rules, yes, no, rules.outside),)
            result = bids[0].outcome
        policy[left, last, total] = bids
        return result

    return play(years, seed, stock), policy


def vendor(rotating, returning, share=F(1, 2)):
    """A uniform nonnegative fee chosen before the seller learns the buyer's type."""
    if not 0 <= share <= 1:
        raise ValueError("Invalid probability of rotating suppliers")

    def revenue(fee):
        mass = share * (rotating >= fee) + (1 - share) * (returning >= fee)
        return fee * mass, -fee

    fee = max({0, rotating, returning}, key=revenue)
    return fee, revenue(fee)[0]
