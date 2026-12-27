"""Conditional circuit supply under two dated constraints. Normalized quantities."""

import argparse
import json
from fractions import Fraction as Q
from itertools import combinations
from pathlib import Path


def capacity(stock, domestic, balance=0, later=0):
    """No unrelated prior reservations. A negative balance requires a different case."""
    if min(stock, domestic, balance, later) < 0 or domestic + later > stock:
        raise ValueError("Inconsistent supply, credit or domestic service")
    return min(Q(balance + domestic, 2), stock - domestic - later)


def effective(stock, orders, home_speed, partner_speed, balance=0, later=0):
    """Orders in original service units, balance and later in physical chips."""
    if home_speed <= 0 or partner_speed <= 0:
        raise ValueError("Productivities must be positive")
    u = Q(orders, home_speed)
    x = capacity(stock, u, balance, later)
    return u, x, x * partner_speed


def accepted(stock, domestic, supply, permission, demand, *, balance=0, later=0):
    if min(supply, permission, demand) < 0:
        raise ValueError("Quantities cannot be negative")
    return min(capacity(stock, domestic, balance, later), supply, permission, demand)


def mean_bounds(stock, low, center, high, balance=0, later=0):
    """Commitment before observing orders, extremal mean with adjustment after them."""
    if not low <= center <= high:
        raise ValueError("Mean outside interval")
    lo, mid, hi = [capacity(stock, u, balance, later) for u in (low, center, high)]
    f = Q(center - low, high - low) if high > low else Q(0)
    return min(lo, hi), (1 - f) * lo + f * hi, mid


def enumerate_mean(stock, lower, mu, upper, balance=0, later=0, step=1):
    """Evaluate all one- and two-point distributions with this mean on a rational grid."""
    v = {
        Q(i, step): capacity(stock, Q(i, step), balance, later)
        for i in range(lower * step, upper * step + 1)
    }
    candidates = [v[mu]] if mu in v else []
    for a, b in combinations(v, 2):
        if a < mu < b:
            candidates.append(((b - mu) * v[a] + (mu - a) * v[b]) / (b - a))
    if not candidates:
        raise ValueError("No distribution on grid")
    return {
        "trials": len(candidates),
        "bounds": [min(v.values()), min(candidates), max(candidates)],
    }


def fmt(n):
    return int(n) if int(n) == n else str(n)


def output():
    s = 120
    table = []
    for orders in (108, 60):
        for speed in (Q(1), Q(27, 20), Q(2), Q(3)):
            u, x, same = effective(s, orders, speed, speed)
            assert x == effective(s, orders, speed, 1)[-1]
            table.append([fmt(v) for v in (orders, speed, u, x, same)])
    low, mu, high = 54, 80, 108
    bounds = mean_bounds(s, low, mu, high)
    trials = enumerate_mean(s, low, mu, high, step=2)
    if tuple(trials["bounds"]) != bounds:
        raise ValueError("Distribution bounds")
    timing = []
    for before in (0, 18, 42, 54, 72, 90):
        later = 90 - before
        row = [
            before,
            later,
            capacity(s, before, later=later),
            capacity(s, before, balance=18, later=later),
        ]
        timing.append([fmt(a) for a in row])
    switches = []
    for u in (60, 80, 96, 108):
        for name, supply, approval, demand in (
            ("all", 120, 120, 120),
            ("line", 15, 120, 120),
            ("license", 120, 18, 120),
            ("buyer", 120, 120, 12),
            ("refusal", 120, 120, 0),
        ):
            x = accepted(s, u, supply, approval, demand)
            switches.append([u, name, supply, approval, demand, fmt(x)])
    return {
        "scope": "One hypothetical type, zero initial balance by default. Divisible.",
        "stock": s,
        "serviceColumns": [
            "US service due",
            "US multiplier",
            "US chips",
            "export upper",
            "shared service upper",
        ],
        "service": table,
        "timingColumns": ["early", "later", "upper", "upper with opening balance 18"],
        "timing": timing,
        "limitsColumns": [
            "early",
            "case",
            "extra supply limit",
            "licensing limit",
            "willing purchases",
            "feasible upper",
        ],
        "limits": switches,
        "support": [low, mu, high],
        "distributions": trials["trials"],
        "bounds": [fmt(x) for x in bounds],
        "certificates": {
            "delivery": [s, *[x for row in table[:3] for x in row[2:4]]],
            "commitment": [
                s,
                low,
                mu,
                high,
                bounds[0].numerator,
                bounds[1].numerator,
                bounds[1].denominator,
                bounds[2].numerator,
            ],
            "order": [s, *[timing[i][j] for i in [0, 2, 5] for j in (0, 1, 2, 3)]],
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    flags = parser.add_mutually_exclusive_group(required=True)
    flags.add_argument("--build", action="store_true")
    flags.add_argument("--root", type=Path)
    flags.add_argument("--check", action="store_true")
    opt = parser.parse_args()
    result = output()
    dest = Path(__file__).with_suffix(".json")
    if opt.build:
        dest.write_text(json.dumps(result, indent=2) + "\n")
    elif result != json.loads(dest.read_text()):
        raise ValueError("Quantity scenario changed")
    print(f"Checked {len(result['service'])} cases and {result['distributions']} distributions")
