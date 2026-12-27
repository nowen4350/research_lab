"""Price-taking households, coordinated national suppliers and contingent trade."""

import argparse
import json
from decimal import Decimal as D
from decimal import localcontext
from fractions import Fraction as Q
from itertools import product
from pathlib import Path

from data.evidence import read

HERE = Path(__file__).resolve().parent
OUT = HERE / "service-trade.json"
SCALES = (1, Q(5, 4), 2, Q(5, 2), 4, 10, 100, 1000)
ELASTICITY = (Q(1, 3), Q(1, 2), Q(2, 3), Q(3, 4), Q(1), Q(2), Q(5))


def utility(x, y):
    return 2 * x * y / (x + y)


def income(x, y, a, b):
    """Market supplies x,y. The named country supplies a,b in these totals."""
    if not x > 0 or not y > 0 or min(a, b, x - a, y - b) < 0:
        raise ValueError("Outside the two-market model")
    return 2 * (a * y**2 + b * x**2) / (x + y) ** 2


def response(a, b, u, v):
    """Exact best response with own capacities a,b and rival deliveries u,v."""
    if min(a, b, u, v) < 0 or not u + v or not (a + u) or not (b + v):
        raise ValueError("Both markets and the rival must be present")
    x, y = a + u, b + v
    # At share q=X/(X+Y), expand both until one capacity binds.
    # Maximize the minimum of two affine lines less a common quadratic.
    q = min((y + 2 * u) / (2 * (u + v)), max(x / (x + y), (2 * u - x) / (2 * (u + v))))
    total = min(x / q, y / (1 - q))
    supply = q * total - u, (1 - q) * total - v
    if min(*supply, a - supply[0], b - supply[1]) < 0:
        raise ValueError("Share solution violates ownership")
    return supply


def game(k, s, t):
    """s is the share of the growing service, t the share of its complement."""
    if not k >= 1 or not 0 <= s <= 1 or not 0 <= t < Q(1, 2):
        raise ValueError("Outside the theorem")
    k, s, t = map(Q, (k, s, t))
    u = (1 - s) * k
    z = min(k, (1 + 2 * u) / (1 - 2 * t))
    if response(s * k, t, u, 1 - t) != (z - u, t) or response(u, 1 - t, z - u, t) != (u, 1 - t):
        raise ArithmeticError("Quantity is not stable")
    a = income(k, Q(1), s * k, t)
    b = income(k, Q(1), u, 1 - t)
    c = income(z, Q(1), z - u, t)
    d = income(z, Q(1), u, 1 - t)
    base = (s + t) / 2
    if not (c >= a and b >= d and c + d <= a + b and a + b == utility(k, Q(1))):
        raise ArithmeticError("Check welfare ordering")
    if (z < k) != ((2 * (s - t) - 1) * k > 1) or (a >= base) != ((k - 1) * s <= (3 * k + 1) * t):
        raise ArithmeticError("Threshold sign changed")
    return [k, z, base, a, b, c, d, (c - a), (b - d), a + b - c - d]


def dec(n):
    return D(n.numerator) / D(n.denominator)


def scale(s, t, k, sigma):
    """CES household aggregate with equal coefficient weights. Y=1."""
    with localcontext() as ctx:
        ctx.prec = 54
        s, t, k, sigma = map(dec, (s, t, k, sigma))
        rho = 1 - 1 / sigma
        p = k ** (-1 / sigma)
        output = ((1 + k**rho) / 2) ** (1 / rho) if rho else k.sqrt()
        a = output * (s * p * k + t) / (1 + p * k)
        return [
            round(x * 1_000_000)
            for x in (p, output, 2 * a / (s + t), 2 * (output - a) / (2 - s - t))
        ]


def payoff():
    with localcontext() as ctx:
        ctx.prec = 54
        r = D(39).sqrt()
        b = 3 * r / (8 * (5 + r))
        d = 64 * b / 39
        q = 1 / (1 - 2 * b)
        dx = 1 / (2 * (1 - b))
        dy = D(32) / 25
        ax = (8 + 32 * b) / 25
        ay = dy * (1 - b)
        for stay, grab in [(ax, dx), (ay, dy)]:
            if abs(stay - (1 - d) * grab - d / 2) > D("1e-50"):
                raise ArithmeticError("Binding constraint failed")
        return [round(v * 10**9) for v in (b, d, q, ax, ay, dx, dy, D(9) / 64, D(3) / 13)]


def inputs():
    stocks = read(HERE / "vintage.json")["observed"]["stock_2022_25"]
    h = read(HERE / "chip-receipts.json")["by_location"]
    return [stocks[g][-1] for g in ("CN", "US")] + [
        n for g in ("CN", "US") for n in h[g]["2025 Q4"]["tenths_H"]
    ]


def shares(data):
    c, u, *h = data
    m = Q(u, c + u)
    for i, j in product(range(3), repeat=2):
        s = Q(h[j + 3], h[i] + h[j + 3])
        tag = str(i) + str(j)
        yield "US" + tag, s, m
        yield "CN" + tag, 1 - m, 1 - s


def summarize():
    source = inputs()
    cases = list(shares(source))
    rows = {}
    cert = {
        "stocks": source,
        "balanced": [4, 1, 100, 160, 50, 32, 128],
        "holdings": [3, 16, 3, 11, 1, 5, 2, 1],
        "pact": [9, 64, 3, 13, 1, 3, 7, 20],
    }
    elasticity = {}
    for label, s, t in cases:
        values = [game(k, s, t) for k in SCALES]
        rows[label] = {
            "shares": [str(s), str(t)],
            "first_loss_above": str((s + t) / (s - 3 * t)) if s > 3 * t else None,
            "hold_back_above": str(1 / (2 * (s - t) - 1)) if 2 * (s - t) > 1 else None,
            "games": [[str(n) for n in g] for g in values],
        }
        if label.endswith("11"):
            central = values[SCALES.index(4)]
            cert[label] = [
                n for term in (s, t, *central) for n in (term.numerator, term.denominator)
            ]
            elasticity[label] = {
                str(sigma): [scale(s, t, k, sigma) for k in SCALES] for sigma in ELASTICITY
            }
    balances = [
        [str(x), str(y), str(utility(Q(x), Q(y))), str(income(Q(x), Q(y), Q(x), 0))]
        for x, y in [
            (1, 1),
            (4, 1),
            (4, Q(4, 3)),
            (4, 2),
            (4, 4),
            (1000, 1),
            (1000, 16),
            (1000, 17),
        ]
    ]
    return {
        "scales": [str(k) for k in SCALES],
        "columns": [
            "potentialX",
            "soldX",
            "beforeA",
            "fullA",
            "fullB",
            "stableA",
            "stableB",
            "privateGain",
            "partnerLoss",
            "netLoss",
        ],
        "ownership": rows,
        "elasticity_ppm": ["price", "world", "A_over_base", "B_over_base"],
        "elasticity": elasticity,
        "both_xy_world_pureX": balances,
        "pact_billionths": [
            "share",
            "discount",
            "bestDeviationX",
            "steadyX",
            "steadyY",
            "defectX",
            "defectY",
            "checkedShare",
            "checkedDiscount",
        ],
        "pact": payoff(),
        "certificates": cert,
    }


def run():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--build", action="store_true")
    mode.add_argument("--check", action="store_true")
    mode.add_argument(
        "--root", type=Path, help="Recompute from in-repository series in either replay"
    )
    a = p.parse_args()
    data = summarize()
    if a.build:
        OUT.write_text(json.dumps(data, indent=2) + "\n")
    elif data != read(OUT):
        raise ValueError("Review terms of trade results")
    print(
        len(data["ownership"]) * len(SCALES),
        "two-country equilibria,",
        2 * len(ELASTICITY) * len(SCALES),
        "elasticity cases, one settlement comparison",
    )


if __name__ == "__main__":
    run()
