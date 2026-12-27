"""An expiring price, two possible fallback values and an observable veto."""

import argparse
import json
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import combinations_with_replacement, product
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent


class Outcome(NamedTuple):
    action: str
    us: int
    china: int


def refusal(force=(-1, -4), enforce=1, damage=4, settlement=None):
    """Pressure costs one even if withdrawn. An optional spot deal comes first."""
    response = Outcome("enforce", enforce, -damage) if enforce > 0 else Outcome("drop", 0, 0)
    if response.china < -3:
        response = Outcome("concede", 3, -3)
    pressure = response._replace(us=response.us - 1)
    default = max(Outcome("wait", 0, 0), pressure, Outcome("force", *force), key=lambda o: o.us)
    if settlement is not None:
        payment = min(settlement, -default.china)
        if payment >= default.us:
            return Outcome("settle", payment, -payment)
    return default


@dataclass(frozen=True)
class Pact:
    surplus: int = 20
    delay: int = 6
    us_bond: int = 0
    cn_bond: int = 0
    low: int | Fraction = 1
    high: int | Fraction = 9
    us_exit: int = 2

    def __post_init__(self):
        terms = self.delay, self.us_bond, self.cn_bond, self.us_exit, self.low
        if min(terms) < 0 or not self.low <= self.high <= self.surplus - self.delay - self.us_exit:
            raise ValueError("Review must leave enough for both exits")

    def after(self, x, v):
        """Compare keeping to the optimal new US offer, after setup is sunk."""
        if not 0 <= x <= self.surplus or v not in (self.low, self.high):
            raise ValueError("Illegal payment or state")
        residual = self.surplus - self.delay - v
        if x < v - self.cn_bond:
            return Outcome("China", residual + self.cn_bond, v - self.cn_bond)
        if self.surplus - x < residual - self.us_bond:
            return Outcome("US", residual - self.us_bond, v + self.us_bond)
        return Outcome("keep", self.surplus - x, x)

    def optimum(self, a, b):
        """One report with unnormalized joint masses a (low) and b (high)."""
        if min(a, b) < 0 or a + b == 0:
            raise ValueError("Invalid report")
        overlap = self.high - self.low <= self.delay + self.us_bond + self.cn_bond
        price = max(0, self.high - self.cn_bond) if overlap or a < b else self.low
        return price, 0 if overlap else min(a, b)


WAIT = Outcome("wait", 0, 0)


def offer_rule(pact, us_probability):
    """Equivalent veto game if the last proposer is drawn only after a veto."""
    if not 0 <= us_probability <= 1:
        raise ValueError("Invalid probability")
    retained = pact.surplus - pact.delay - pact.us_exit

    def expected(v):
        return us_probability * v + (1 - us_probability) * retained

    return replace(pact, low=expected(pact.low), high=expected(pact.high))


def solve(pact, reports=((1, 1),), outside=WAIT, fee=0):
    """US proposes. Each invests 9. The signing payment can run either way."""
    weight = us = china = reopened = 0
    quotes = []
    for a, b in reports:
        x, predicted = pact.optimum(a, b)
        quotes.append(str(x) if isinstance(x, Fraction) else x)
        observed = 0
        for w, v in ((a, pact.low), (b, pact.high)):
            path = pact.after(x, v)
            us += w * path.us
            china += w * path.china
            observed += w * (path.action != "keep")
        if observed != predicted:
            raise AssertionError("Veto mismatch")
        weight += a + b
        reopened += observed
    if not weight:
        raise ValueError("No reports")
    payment = outside.china + 9 - Fraction(china, weight)
    advantage = Fraction(us, weight) - 9 - fee - payment - outside.us
    return {
        "quotes": quotes,
        "if_signed_reopened": str(Fraction(reopened, weight)),
        "payment_to_china": str(payment),
        "gain_over_refusal": str(advantage),
        "choice": "sign" if advantage >= 0 else outside.action,
    }


def enumerate_path(p, x, v):
    """Independent game tree. Enumerate reoffers, include exit, then both vetoes."""
    budget = p.surplus - p.delay
    options = [(budget - y, y) if y >= v else (p.us_exit, v) for y in range(budget + 1)]
    us, cn = max(options + [(p.us_exit, v)], key=lambda pair: pair[0])
    keep = Outcome("keep", p.surplus - x, x)
    second = Outcome("China", us + p.cn_bond, cn - p.cn_bond)
    first = Outcome("US", us - p.us_bond, cn + p.us_bond)
    return max(max(keep, second, key=lambda o: o.china), first, key=lambda o: o.us)


def exhaustive():
    """Small inputs, both boundaries, unequal and zero state weights."""
    games = paths = pools = comparisons = 0
    for d, u, c in product(range(5), range(3), range(3)):
        for low, high in combinations_with_replacement(range(7 - d), 2):
            p = Pact(7, d, u, c, low, high, 1)
            games += 1
            flags = []
            for x in range(p.surplus + 1):
                pair = []
                for v in (low, high):
                    actual = enumerate_path(p, x, v)
                    if p.after(x, v) != actual:
                        raise AssertionError((p, x, v, actual))
                    paths += 1
                    pair.append(actual.action != "keep")
                flags.append(pair)
            for a, b in product(range(4), repeat=2):
                if a + b:
                    costs = [a * i + b * j for i, j in flags]
                    quote, bound = p.optimum(a, b)
                    if min(costs) != bound or costs[quote] != bound:
                        raise AssertionError((p, a, b, costs))
                    pools += 1
                    comparisons += len(costs)
    if not comparisons:
        raise AssertionError("Empty grid")
    return dict(games=games, paths=paths, pools=pools, quotes=comparisons)


def results():
    p = Pact()
    cases = {
        "slow": (replace(p, delay=8), 1, 1),
        "middle": (p, 1, 1),
        "fast": (replace(p, delay=2), 1, 1),
        "bond": (replace(p, us_bond=1, cn_bond=1), 1, 1),
        "short": (replace(p, us_bond=1), 1, 1),
        "low_report": (p, 3, 1),
        "high_report": (p, 1, 3),
        "known": (replace(p, low=9), 1, 1),
    }
    certificates = {}
    for name, (game, a, b) in cases.items():
        x, missed = game.optimum(a, b)
        certificates[name] = [
            game.surplus,
            game.delay,
            game.us_bond,
            game.cn_bond,
            game.low,
            game.high,
            a,
            b,
            x,
            missed,
            game.delay * missed,
        ]
    return {
        "certificates": certificates,
        "grid": exhaustive(),
        "delays": [solve(replace(p, delay=d)) for d in range(10)],
        "high_out_of_six": [solve(p, ((6 - i, i),)) for i in range(7)],
        "us_proposes": {
            str(q): solve(offer_rule(p, q)) for q in (0, Fraction(3, 4), Fraction(4, 5), 1)
        },
        "repairs": {
            "both_bonds": solve(replace(p, us_bond=1, cn_bond=1)),
            "test": solve(p, ((3, 1), (1, 3))),
            "costly_test": solve(p, ((3, 1), (1, 3)), fee=1),
            "certain_high": solve(replace(p, low=9)),
            "certain_mean": solve(replace(p, low=5, high=5)),
        },
        "refusal": [
            {"outside": option._asdict(), **solve(replace(p, delay=7), outside=option)}
            for option in (
                refusal(enforce=0),
                refusal(),
                refusal(force=(3, -4)),
                refusal(force=(3, -4), settlement=4),
                refusal(force=(3, -7)),
            )
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--print", action="store_true", help="Emit the full public record")
    args = parser.parse_args()
    record = results()
    if args.print:
        print(json.dumps(record, indent=2))
    elif record != json.loads((HERE / "shifting.json").read_text()):
        raise SystemExit("Recheck shifting.json")
    else:
        print("Matched shifting.json", record["grid"], len(record["certificates"]), "certificates")
