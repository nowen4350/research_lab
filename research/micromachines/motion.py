"""Exact observations of three-state chains. State 0 is visible, states 1 and 2 look alike."""

import argparse
import json
from fractions import Fraction as F
from pathlib import Path

HERE = Path(__file__).resolve().parent


def kernel(*rows):
    if len(rows) != 3 or any(
        len(row) != 3 or any(x < 0 for x in row) or sum(row) != 1 for row in rows
    ):
        raise ValueError("Expected a stochastic matrix with three states")
    return tuple(tuple(map(F, row)) for row in rows)


def eighths(*rows):
    return kernel(*(tuple(F(x, 8) for x in row) for row in rows))


WEATHER = eighths((0, 4, 4), (2, 4, 2), (2, 2, 4))
ONE = eighths((4, 2, 2), (2, 4, 2), (2, 2, 4))
TWO = eighths((4, 3, 1), (2, 2, 4), (2, 3, 3))
THREE = eighths((4, 3, 1), (2, 5, 1), (2, 0, 6))


def visible(p):
    """A and X have a Markov evolution for every initial distribution under this equality."""
    rows = tuple((a, b + c) for a, b, c in p)
    if rows[1] != rows[2]:
        raise ValueError("The two hidden states have different probabilities of returning to A")
    return rows[:2]


def entry(p):
    return p[0][1] / (1 - p[0][0])


def stationary(p):
    """Solve the balance equations, then check all three flows independently."""
    if visible(p) != visible(ONE):
        raise ValueError("Expected the instrument in the three-machine example")
    a = F(1, 3)
    b = (a * p[0][1] + (1 - a) * p[2][1]) / (1 - p[1][1] + p[2][1])
    pi = (a, b, 1 - a - b)
    if tuple(sum(pi[i] * p[i][j] for i in range(3)) for j in range(3)) != pi:
        raise ArithmeticError("Balance check failed")
    return pi


def current(p):
    pi = stationary(p)
    return pi[0] * p[0][1] - pi[1] * p[1][0]


def family(r, s, t):
    """Conditional chance of B on entering X from A, B or C respectively."""
    r, s, t = map(F, (r, s, t))
    return kernel(
        (F(1, 2), r / 2, (1 - r) / 2),
        (F(1, 4), 3 * s / 4, 3 * (1 - s) / 4),
        (F(1, 4), 3 * t / 4, 3 * (1 - t) / 4),
    )


def bounds(r):
    """Keep entry fixed. Both extremes are attained by members of the family."""
    return current(family(r, 1, 1)), current(family(r, 0, 0))


def frames(p, k):
    """P(B | A followed by k consecutive X), with the newest frame at the right."""
    if k < 1 or visible(p) != visible(ONE):
        raise ValueError("Expected a positive run length in the three-machine example")
    b = entry(p)
    for _ in range(1, k):
        b = (b * p[1][1] + (1 - b) * p[2][1]) / (1 - p[1][0])
    return b


def recover(first, second, third):
    """Identify current from exact, conditional proportions on the first three X frames."""
    r, u, w = map(F, (first, second, third))
    if not all(0 <= value <= 1 for value in (r, u, w)):
        raise ValueError("Expected probabilities")
    if r == u:
        if w != u:
            raise ValueError("A fixed point cannot move at the next step")
        return F(0)
    d = (w - u) / (u - r)
    t = u - r * d
    if not (0 <= t <= 1 and 0 <= t + d <= 1):
        raise ValueError("No compatible hidden transition probabilities")
    return (r - u) / (8 - 6 * d)


def accuracy(left, right, k, *, prior=F(1, 2), flip=F(0), missing=F(0)):
    """Choose one of two models, given that the kth X was reached. Prior favors the right."""
    if not (0 <= prior <= 1 and 0 <= flip <= 1 and 0 <= missing <= 1):
        raise ValueError("Invalid prior or instrument probabilities")
    a, b = [flip + (1 - 2 * flip) * frames(p, k) for p in (left, right)]
    read = max((1 - prior) * a, prior * b) + max((1 - prior) * (1 - a), prior * (1 - b))
    return missing * max(1 - prior, prior) + (1 - missing) * read


def evidence():
    from signs import comparisons
    from timed import comparison

    coarse = visible(ONE)
    if not all(visible(p) == coarse for p in (TWO, THREE)):
        raise ValueError("Different visible kernels")
    r = entry(TWO)
    return {
        "weather": visible(WEATHER),
        "instrument": coarse,
        "stationary_current": [current(p) for p in (ONE, TWO, THREE)],
        "unrestricted_current_bounds": [bounds(0)[0], bounds(1)[1]],
        "given_entry_3_of_4": bounds(r),
        "from_three_proportions": [
            recover(*(frames(p, k) for k in (1, 2, 3))) for p in (ONE, TWO, THREE)
        ],
        "same_two_proportions": [
            {"second": frames(p, 2), "third": frames(p, 3), "current": current(p)}
            for p in (TWO, family(r, F(3, 8), F(3, 8)))
        ],
        "given_k_visible_X": [
            {
                "k": k,
                "b_given_one": frames(ONE, k),
                "b_given_two": frames(TWO, k),
                "accuracy": accuracy(ONE, TWO, k),
                "gain_before_waiting": F(3, 4) ** (k - 1) * (accuracy(ONE, TWO, k) - F(1, 2)),
            }
            for k in range(1, 5)
        ],
        "noisy_first": accuracy(ONE, TWO, 1, flip=F(1, 10), missing=F(1, 5)),
        "timed_pair": comparison(TWO, THREE),
        "finite_budget": comparisons(ONE, TWO, THREE),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report = json.dumps(evidence(), default=str, indent=2)
    if args.check:
        if report + "\n" != (HERE / "motion.json").read_text():
            raise ValueError("The exact measurements differ from the reviewed results")
        print("Verified three hidden chains, four frame timings, a timed pair and ten count laws.")
    else:
        print(report)
