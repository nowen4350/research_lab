"""Finite observation budgets. Sum all outcomes under the three-state model, without sampling."""

from fractions import Fraction as F
from functools import cache
from math import comb, lcm


@cache
def verdicts(d, null):
    """For d recorded changes, allocate at most 1/40 to each exact conditional tail."""
    if d < 0 or not 0 < null < 1:
        raise ValueError("Need a change count and a nondegenerate null probability")
    yes, total = null.as_integer_ratio()
    mass = total**d
    answers = []
    lower = 0
    for i in range(d + 1):
        upper = mass - lower
        lower += comb(d, i) * yes**i * (total - yes) ** (d - i)
        answers.append(
            "positive" if 40 * upper <= mass else "negative" if 40 * lower <= mass else "open"
        )
    return answers


def rates(n, positive, negative, *, null=F(1, 2)):
    """Each entry gives a B-to-C change, a C-to-B change or neither."""
    if n < 1 or min(positive, negative) < 0 or positive + negative > 1:
        raise ValueError("Need a positive budget and valid change probabilities")
    scale = lcm(positive.denominator, negative.denominator)
    a, b = int(scale * positive), int(scale * negative)
    weights = {"positive": 0, "negative": 0, "open": 0}
    for d in range(n + 1):
        common = comb(n, d) * (scale - a - b) ** (n - d)
        for i, answer in enumerate(verdicts(d, null)):
            weights[answer] += common * comb(d, i) * a**i * b ** (d - i)
    if sum(weights.values()) != scale**n:
        raise ArithmeticError("Missing count outcomes")
    return {name: F(w, scale**n) for name, w in weights.items()}


def observe(p, n, *, retain_c=F(1), correct=False):
    if not 0 < retain_c <= 1:
        raise ValueError("Need positive retention after either state")
    r = p[0][1] / (1 - p[0][0])
    plus, minus = r * p[1][2], (1 - r) * p[2][1] * retain_c
    null = 1 / (1 + retain_c) if correct else F(1, 2)
    return rates(n, plus, minus, null=null)


def comparisons(one, two, three):
    experiments = {}
    for n in (32, 128):
        rows = {
            "one": observe(one, n),
            "two": observe(two, n),
            "three": observe(three, n),
            "one_selective": observe(one, n, retain_c=F(1, 4)),
            "one_corrected": observe(one, n, retain_c=F(1, 4), correct=True),
        }
        experiments[str(n)] = {
            key: {outcome: round(float(prob), 8) for outcome, prob in values.items()}
            for key, values in rows.items()
        }
    return experiments
