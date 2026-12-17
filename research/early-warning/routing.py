"""Which uncertainty is worth resolving? An invented warehouse example in exact arithmetic."""

import sys
from fractions import Fraction as F
from itertools import product
from math import comb, factorial, lcm
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "value-of-information"))
try:
    from voi import Problem, State, World, evaluate, planner
finally:
    sys.path.pop(0)

REGIMES = ((1, 3), (3, 1))
COSTS = {"link": F(3, 100), "pilot": F(1, 10), "neighbor": F(1, 100)}
CHANGE = F(1, 4)


def beta(a, b):
    return F(factorial(a - 1) * factorial(b - 1), factorial(a + b - 1))


def predictive(prior, *counts):
    """Four flagged shipments in each batch, with a shared depot-specific rate."""
    a, b = prior
    k = sum(counts)
    weight = beta(a + k, b + 4 * len(counts) - k) / beta(a, b)
    for u in counts:
        weight *= comb(4, u)
    return weight


def model(*, shared):
    """A latent regime can be shared across depots. The rate within each depot is local."""
    distribution = []
    for x, y, z, w in product(range(1, 5), range(5), range(5), range(5)):
        # Exchangeable flags under the usual policy. This is an assumption.
        usual = F(comb(7, x) * comb(3, 4 - x), comb(10, 4))
        joint = F(0)
        for regime in REGIMES:
            peer = predictive(regime, w) if shared else sum(predictive(r, w) for r in REGIMES) / 2
            joint += predictive(regime, y, z) * peer / 2
        distribution.append(
            (
                usual * joint,
                {"link": str(x), "pilot": str(z), "neighbor": str(w)},
                {"keep": 0, "reroute": y - x - CHANGE},
            )
        )
    if sum(row[0] for row in distribution) != 1:
        raise ValueError("The predictive distribution must sum to one")
    scale = lcm(*(p.denominator for p, _, _ in distribution))
    return Problem(COSTS, tuple(World(int(p * scale), a, u) for p, a, u in distribution))


def comparisons():
    problems = {k: model(shared=k) for k in (False, True)}
    for assumed, problem in problems.items():
        choose = planner(problem)
        for budget in range(4):
            for true, other in problems.items():
                value = evaluate(other, budget, choose)
                yield {
                    "assume_shared": assumed,
                    "actually_shared": true,
                    "budget": budget,
                    "first": choose(State(budget)),
                    "net": value.net,
                    "checks": value.questions,
                }


if __name__ == "__main__":
    print("Assumed shared | Actual shared | Budget | First | Expected net gain | Checks")
    for case in comparisons():
        print("  ".join(f"{float(x):.5f}" if isinstance(x, F) else str(x) for x in case.values()))
