"""Synthetic examples. Counts, losses and conditional probabilities use exact arithmetic."""

from dataclasses import dataclass
from fractions import Fraction as F


@dataclass
class Stage:
    slots: int | None
    unit_cost: int
    queued: int = 0
    spent: int = 0

    def step(self, arrivals):
        available = self.queued + arrivals
        completed = available if self.slots is None else min(available, self.slots)
        self.queued = available - completed
        self.spent += self.unit_cost * completed
        return completed


def organization(*, teams=2, days=10, requests=12, free_code=False, reviewers=16, releases=20):
    """Independent discovery/coding queues feed a single shared review and release."""
    if teams < 1 or min(days, requests, reviewers, releases) < 0:
        raise ValueError("Expected a team and nonnegative counts")
    lines = [(Stage(10, 2), Stage(None, 0) if free_code else Stage(6, 5)) for _ in range(teams)]
    review, release = Stage(reviewers, 3), Stage(releases, 1)
    delivered = 0
    for _ in range(days):
        ready = sum(code.step(discovery.step(requests)) for discovery, code in lines)
        delivered += release.step(review.step(ready))
    stages = [stage for line in lines for stage in line] + [review, release]
    return {
        "delivered": delivered,
        "backlog": sum(s.queued for s in stages),
        "review_queue": review.queued,
        "spent": sum(s.spent for s in stages),
    }


def value(states, damage, prevention, fee=0):
    """Each row is (probability mass, conditional event risk, P(signal + | state)).
    Conditional on the state, the signal is independent of event occurrence.
    """
    if sum(w for w, _, _ in states) != 1 or any(not 0 <= x <= 1 for row in states for x in row):
        raise ValueError("Invalid probability model")
    if min(damage, prevention, fee) < 0:
        raise ValueError("Negative loss")
    expected = sum(w * risk * damage for w, risk, _ in states)
    # Work in unnormalized mass so even impossible signals contribute exactly zero.
    informed = 0
    for positive in (True, False):
        mass = loss = 0
        for w, risk, signal in states:
            joint = w * (signal if positive else 1 - signal)
            mass += joint
            loss += joint * risk * damage
        informed += min(loss, mass * prevention)
    return min(expected, prevention) - informed - fee


def commissioned(deliveries, parts, opening=0):
    """One delivered configuration and one compatible kit per commissioned unit."""
    waiting, inventory = 0, opening
    if opening < 0:
        raise ValueError("Negative inventory")
    for ready, received in zip(deliveries, parts, strict=True):
        if min(ready, received) < 0:
            raise ValueError("Negative flow")
        waiting += ready
        inventory += received
        installed = min(waiting, inventory)
        waiting -= installed
        inventory -= installed
        yield installed, waiting, inventory


def signals():
    # Both uncertain and known-risk worlds have marginal event probability 0.001.
    for name, hit, false_alarm in [
        ("perfect", 1, 0),
        ("selective", F(9, 10), F(1, 100)),
        ("noisy", F(9, 10), F(1, 5)),
    ]:
        yield name, [(F(1, 100), F(1, 10), hit), (F(99, 100), 0, false_alarm)]
    yield "known", [(1, F(1, 1000), F(1, 2))]


if __name__ == "__main__":
    for reviewers in (12, 16, 24):
        for free in (False, True):
            print(reviewers, free, organization(reviewers=reviewers, free_code=free))
    for free in (False, True):
        daily = organization(days=1, free_code=free)["delivered"]
        for parts in ([16] * 10, [16] * 4 + [0] * 4 + [16] * 2):
            path = list(commissioned([daily] * 10, parts, opening=16))
            print("commissioned", free, sum(parts), sum(row[0] for row in path), path[-1])
    for name, states in signals():
        print(name, value(states, damage=10000, prevention=50, fee=1))
