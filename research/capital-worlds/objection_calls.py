"""A small composable filing game, conditional on the measured three-order rate.

Public analytical exercise. Keep observable applications and decisions
separate from the latent joint law of physical calls. All preference and
agency parameters are scenarios, never estimates.
"""

import json
from datetime import date
from itertools import combinations
from math import comb, floor, fsum, isclose, isfinite

from objection_cadence import deadlines
from objection_release import artifact


def capacity(usable=1.0, first=150):
    """Minimum missed tonnes after every prefix, including early bottlenecks."""
    b = json.loads(artifact("pairing").read_text())["line"]["batch"]
    gross = b["gross"]
    one = b["one"]["rates"]["buyer"]
    quantity = one["cut_t"]
    if not 0 <= usable <= 1 or (quantity, one["days"], gross) != (1500, 348, 1700):
        raise ValueError("Batch assumptions changed")
    start = date(2018, 8, 1)
    dates = deadlines(start, 5, first, 17)
    return tuple(
        max(
            [0.0]
            + [
                k * quantity * i / 5 - gross * usable * (t - start).days / 365
                for i, t in enumerate(dates, 1)
            ]
        )
        for k in range(4)
    )


def law(q, kind):
    """Number called among all three, uniformly distributed over subsets given size."""
    if not 0 <= q <= 1:
        raise ValueError("Bad purchase probability")
    if kind == "common":
        return (1 - q, 0.0, 0.0, q)
    if kind == "independent":
        return tuple(comb(3, k) * q**k * (1 - q) ** (3 - k) for k in range(4))
    if kind == "spread":
        j = min(2, floor(3 * q))
        mass = [0.0] * 4
        mass[j + 1] = 3 * q - j
        mass[j] = 1 - mass[j + 1]
        return tuple(mass)
    raise ValueError("Unknown call dependence")


def shortfall(need, gap, d1, common_review=False):
    """Expected physical deficit at each number of contested applications.

    Given the number of active products, active and contested products
    intersect in a hypergeometric count. Only denials on the latter call
    the objector. Vary dependence among the agency's decisions as well.
    """
    if (
        len(need) != 4
        or min(need) < 0
        or not isclose(fsum(need), 1)
        or len(gap) != 4
        or not 0 <= d1 <= 1
    ):
        raise ValueError("Invalid game")

    def given(k):
        if common_review:
            return d1 * gap[k] + (1 - d1) * gap[0]
        return fsum(comb(k, j) * d1**j * (1 - d1) ** (k - j) * gap[j] for j in range(k + 1))

    return tuple(
        fsum(
            need[r] * comb(r, k) * comb(3 - r, n - k) / comb(3, n) * given(k)
            for r in range(4)
            for k in range(n + 1)
        )
        for n in range(4)
    )


def choice(values, bound):
    """Uniform marginal private cost. Integrate exact upper envelope of v[n]-n c."""
    if not values or not all(map(isfinite, values)) or not 0 < bound < float("inf"):
        raise ValueError("Invalid cost support")
    index = range(len(values))
    breaks = {0.0, bound}
    for i, j in combinations(index, 2):
        cutoff = (values[j] - values[i]) / (j - i)
        if 0 < cutoff < bound:
            breaks.add(cutoff)
    edges = sorted(breaks)
    probability = [0.0] * len(values)
    for a, b in zip(edges[:-1], edges[1:], strict=True):
        optimal = max(index, key=lambda n: values[n] - n * (a + b) / 2)
        probability[optimal] += (b - a) / bound
    if min(probability) < 0 or not isclose(fsum(probability), 1):
        raise ArithmeticError("Cost partition")
    return tuple(probability)


def game(q, kind, penalty, *, d0=0.2, d1=0.8, common_review=False, usable=1.0, first=150):
    if not 0 <= d0 <= d1 <= 1 or not 0 <= penalty < float("inf"):
        raise ValueError("Invalid response")
    gap = capacity(usable, first)
    charge = shortfall(law(q, kind), gap, d1, common_review)
    benefit = (d1 - d0) * 125
    # One seller chooses a portfolio after observing m. The buyer does not
    # see the seller's realized cost when deciding which requests to submit.
    seller = [benefit * n - penalty * deficit for n, deficit in enumerate(charge)]
    reply = [choice(seller[: m + 1], 150) for m in range(4)]
    exposure = [fsum(n * v for n, v in enumerate(x)) for x in reply]
    value = [q * (m * (1 - d0) - (d1 - d0) * mean) for m, mean in enumerate(exposure)]
    menu = choice(value, 0.1)
    joint = tuple(tuple(p * v for v in x) for p, x in zip(menu, reply, strict=True))
    average = fsum(n * v for row in joint for n, v in enumerate(row))
    lost = fsum(charge[n] * v for row in joint for n, v in enumerate(row))
    return {
        "menu": menu,
        "response_three": reply[-1],
        "joint": joint,
        "expected_objections": average,
        "expected_uncovered_t": lost,
        "conditioned_t": charge,
    }


def scenarios():
    return {
        tag: {
            kind: game(0.09, kind, cost, **options) for kind in ("spread", "independent", "common")
        }
        for tag, cost, options in (
            ("no_charge", 0, {}),
            ("charge", 1, {}),
            ("shared_ruling", 1, {"common_review": True}),
            ("current_spare", 1, {"usable": 0.35}),
            ("early", 1, {"first": 67}),
            ("half_price", 0.5, {}),
        )
    }


if __name__ == "__main__":
    print(json.dumps(scenarios(), indent=2))
