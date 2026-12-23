"""A decision to buy one response, evaluated in exact cost units per order."""

from fractions import Fraction as F
from itertools import product

# Automate after a green result? After a red result?
RULES = tuple(product([False, True], repeat=2))


def costs(p, software, check, green_good=F(9, 10), green_bad=F(1, 5)):
    """Enumerate the joint outcomes independently of the closed-form cutoff."""
    if min(check, software) < 0 or not all(0 <= x <= 1 for x in [p, green_good, green_bad]):
        raise ValueError("Expected nonnegative prices and probabilities between zero and one")
    bill = {}
    for rule in RULES:
        total = check
        for mass, green, work in [(1 - p, green_good, 0), (p, green_bad, 40)]:
            for action, probability in zip(rule, (green, 1 - green), strict=True):
                total += mass * probability * (70 + software + work if action else 100)
        bill[rule] = total
    untested = min(100, 70 + software + 40 * p)
    perfect = (1 - p) * min(100, 70 + software) + p * min(100, 110 + software)
    return untested, perfect, bill


def cutoff(lo, hi, a, b, c, d):
    """Supremum of the margin over both untested actions for either orientation."""
    if not 0 <= lo <= hi <= 1 or min(a, b, c, d) < 0:
        raise ValueError("Expected a nonempty probability interval and nonnegative coefficients")

    def margin(good, bad, avoid_good, avoid_bad):
        win = (1 - hi) * good - hi * bad
        avoid = lo * avoid_bad - (1 - lo) * avoid_good
        return min(win, avoid)

    return max(margin(a, b, c, d), margin(c, d, a, b))


if __name__ == "__main__":
    for price in (10, 0):
        for rate in (F(1, 5), F(3, 10), F(2, 5)):
            base, lower, options = costs(rate, price, 0)
            print(
                f"Software {price}, bad share {rate}, best fixed {base}, "
                f"free check {min(options.values())}, perfect {lower}"
            )
