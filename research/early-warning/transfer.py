"""Compute every change in optimal policy as the chance of transfer varies."""

from dataclasses import dataclass
from fractions import Fraction as F
from itertools import pairwise

from routing import Problem, World, evaluate, model, planner


@dataclass(frozen=True)
class Payoffs:
    """Replay a single fixed policy in two possible environments."""

    separate: F
    shared: F

    def value(self, p):
        return (1 - p) * self.separate + p * self.shared

    def crossing(self, other):
        return (self.separate - other.separate) / (
            other.shared - other.separate - self.shared + self.separate
        )


def mixture(a, b, p):
    """P(shared) = p. Preserve the separate normalizing constants of the two models."""
    if a.costs != b.costs or not 0 <= p <= 1:
        raise ValueError("Need compatible costs and a valid probability")
    wa = sum(w.weight for w in a.worlds)
    wb = sum(w.weight for w in b.worlds)
    r, s = p.numerator, p.denominator
    worlds = []
    for u, v in zip(a.worlds, b.worlds, strict=True):
        if u.answers != v.answers or u.utility != v.utility:
            raise ValueError("The environments must have the same outcomes")
        weight = (s - r) * wb * u.weight + r * wa * v.weight
        worlds.append(World(weight, u.answers, u.utility))
    return Problem(a.costs, tuple(worlds))


def optimize(a, b, p, budget):
    policy = planner(mixture(a, b, p))
    return Payoffs(evaluate(a, budget, policy).net, evaluate(b, budget, policy).net)


def envelope(a, b, budget=3):
    """Recover the upper envelope by solving at crossings, using exact arithmetic."""

    def between(left, right):
        if left == right:
            return [left]
        p = left.crossing(right)
        mid = optimize(a, b, p, budget)
        if mid.value(p) == left.value(p):
            # Every fixed policy is affine in p. A line losing at both ends of an
            # interval cannot beat the same winner anywhere inside that interval.
            return [left, right]
        return between(left, mid)[:-1] + between(mid, right)

    return between(optimize(a, b, F(0), budget), optimize(a, b, F(1), budget))


if __name__ == "__main__":
    winners = envelope(model(shared=False), model(shared=True))
    print("Prior interval and expected gain if the depots are separate or related")
    edges = [F(0), *(a.crossing(b) for a, b in pairwise(winners)), F(1)]
    for (lo, hi), winner in zip(pairwise(edges), winners, strict=True):
        print(f"{float(lo):.5f}–{float(hi):.5f}", winner.separate, winner.shared)
