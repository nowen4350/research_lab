"""Give a buyer a public capacity choice before an information seller quotes a fee."""

from dataclasses import dataclass
from fractions import Fraction as F
from functools import cache

from robot_outlook import pair


@dataclass(frozen=True)
class Buyer:
    without: F
    with_data: F

    @property
    def willingness(self):
        return self.with_data - self.without

    def best(self, price):
        return max(self.without, self.with_data - price)


@cache
def buyers(seed, ticks):
    """Return annual rotation and continuing partnership, in that order."""

    def regime(renewal):
        _, private, public, _ = pair(seed, renewal, ticks=ticks)
        return Buyer(private.buyer, public.buyer)

    return regime(0), regime(1)


@dataclass(frozen=True)
class Equilibrium:
    lower: F
    upper: F
    rotate_given_small: F
    expand_if_rotating: F
    expand_overall: F
    cheap_if_small: F


def mixed(cost, prior=F(1, 2), ticks=1):
    """Interior equilibrium only. The continuing buyer stays small with certainty."""
    if not isinstance(prior, (int, F)) or not isinstance(cost, (int, F)):
        raise TypeError("Use an exact cost and prior")
    r2, c2 = buyers(2, ticks)
    r3, c3 = buyers(3, ticks)
    # Both types attain the same gross payoff with disclosure at a given scale.
    # Each is the low-valuation buyer at exactly one scale.
    if not (
        r2.with_data == c2.with_data
        and r3.with_data == c3.with_data
        and 0 < c2.willingness < r2.willingness
        and 0 < r3.willingness < c3.willingness
    ):
        raise ValueError("Continuation ordering changed")
    lower = r3.without - c2.without
    upper = r3.without - r2.without
    posterior = c2.willingness / r2.willingness
    if not (lower < cost < upper and posterior < prior < 1):
        raise ValueError("Outside the interior mixing region")
    stay = posterior * (1 - prior) / (prior * (1 - posterior))
    cheap = (upper - cost) / (upper - lower)
    return Equilibrium(lower, upper, posterior, 1 - stay, prior * (1 - stay), cheap)


if __name__ == "__main__":
    for grid in (1, 2, 4, 16):
        for fee in (20, 22, 24):
            print("ticks", grid, "expansion cost", fee, mixed(fee, ticks=grid))
