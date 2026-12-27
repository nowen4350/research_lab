"""Who goes first when an immediate price change precedes a complementary upgrade?"""

import argparse
import hashlib
import json
from fractions import Fraction as Q
from itertools import product
from pathlib import Path

from service_trade import HERE, game, inputs, scale, shares

from data.evidence import anchors, read

OUT = HERE / "first-upgrade.json"
LEDGER = HERE / "upgrade-evidence.json"
D = Q(9, 10)
RULES = ("open", "strategic", "phased")
COLUMNS = ("baseline", "first", "partner", "lead", "follow", "world")
KLIST = (2, 3, 4, 5, 6, 8, 10, 11, 12, 20, 100, 1000)


def stage(k, s, t, rule):
    """One fast service. A phased opening releases a shared partial improvement."""
    if k <= 1 or rule not in RULES:
        raise ValueError("Check k and market")
    k = Q(k)
    z = min(k, s / (s - 2 * t)) if rule == "phased" and s > 2 * t else k
    _, _, base, a, b, c, d, *_ = game(z, s, t)
    return (base, c, d) if rule == "strategic" else (base, a, b)


def gain(first, base, k, q):
    """q is the discounted weight of the entire balanced tail."""
    if not 0 <= q <= 1:
        raise ValueError("Check time weights")
    return (1 - q) * (first - base) + q * (k - 1) * base


def region(r, k, q):
    """Sign of normalized opening gain at full competitive supply."""
    return q * k * k + (2 * q - (1 - q) * r) * k + 1


def two_sides(pair, k, lag, rule, d=D):
    if lag < 0 or not 0 < d < 1:
        raise ValueError("Check lag and discount")
    q = d**lag
    a, b = (stage(k, s, t, rule) for s, t in pair)
    if tuple(pair[1]) != (1 - pair[0][1], 1 - pair[0][0]) or a[0] + b[0] != 1:
        raise ValueError("The two experiments must use reciprocal claims")
    out = []
    for own, other, (s, t) in ((a, b, pair[0]), (b, a, pair[1])):
        base, x, y = own
        lead = gain(x, base, k, q)
        follow = gain(other[2], base, k, q)
        world = lead + gain(y, 1 - base, k, q)
        if rule == "open":
            r = (s - 3 * t) / (s + t)
            if lead * (1 + k) ** 2 != region(r, k, q) * (k - 1) * base:
                raise ArithmeticError("Factorization failed")
        if (
            not world > 0
            or not follow > 0
            or not k * (1 - base) > y
            or (lag > 0 and follow <= lead)
        ):
            raise ArithmeticError("Check order and second mover incentives")
        out.append([base, x, y, lead, follow, world])
    return out


def bell(v, w, p, d):
    """Twice the gain from starting if the alternative is to wait, then mix."""
    return (2 * v + p * (w - v)) * (1 - d + d * p) - 2 * p * w


def boundary(v, w, d=D):
    """Probability for the opponent that makes this player indifferent."""
    if not 0 < v < w or not 0 < d < 1:
        raise ValueError("No interior timing game")
    lo, hi = Q(0), Q(1)
    for _ in range(65):
        mid = (lo + hi) / 2
        if bell(v, w, mid, d) > 0:
            lo = mid
        else:
            hi = mid
    if not (bell(v, w, lo, d) > 0 >= bell(v, w, hi, d)):
        raise ArithmeticError("Check bracket")
    return lo, hi


def mixture(rows, d=D):
    """Independent stationary play. Both unilateral immediate equilibria also exist."""
    if any(r[3] <= 0 or r[4] <= r[3] for r in rows):
        return None
    probs = [boundary(r[3], r[4], d) for r in reversed(rows)]
    lo, hi = [1 - (1 - probs[0][i]) * (1 - probs[1][i]) for i in (0, 1)]

    def same(a, b):
        if round(a) != round(b):
            raise ArithmeticError("Increase precision")
        return round(a)

    return {
        "start_ppb": [same(a * 10**9, b * 10**9) for a, b in probs],
        "any_ppb": same(lo * 10**9, hi * 10**9),
        "idle_milli": same(1000 * (1 - hi) / hi, 1000 * (1 - lo) / lo),
        "immediate_equilibria": 2,
    }


def quantities(k, lag, table):
    result = {}
    for rule in RULES:
        rows = two_sides(table, k, lag, rule)
        result[rule] = {
            "states": [[round(x * 10**9) for x in r] for r in rows],
            "mix": mixture(rows),
        }
    return result


def flags(pair, k, lag, rule, d=D):
    return [int(r[3] > 0) for r in two_sides(pair, k, lag, rule, d)]


def coalition(row, outside, countries, d=D):
    """Evenly distributed passive rights. Only the first period gain is pledgeable."""
    if not 0 < outside < 1 or countries < 1 or not 0 < d < 1:
        raise ValueError("Check the sponsoring group")
    _, x, y, v, _, world = row
    needed = max(Q(0), -(1 - outside) * v)
    cash = (1 - d) * outside * (x + y - 1) / countries
    future = outside * world / countries
    if cash <= 0 or future < cash:
        raise ValueError("The first gain is not financeable")
    return [needed, cash, future]


def outside_options(pair):
    rows = two_sides(pair, 4, 36, "open")
    result = {}
    for n in (1, 2, 3, 10):
        cases = [coalition(r, Q(1, 10), n) for r in rows]
        result[str(n)] = [
            [round(q * 10**9) for q in (needed, cash, lifetime)]
            + [int(cash >= needed), int(n * cash >= needed)]
            for needed, cash, lifetime in cases
        ]
    return result


def uncertainty(pair):
    """Mix short and long completion lags. Failure leaves the interim state in place."""
    answer = {}
    q = D**36
    volatile = (D**30 + D**42) / 2
    for rule in RULES:
        results = []
        for base, x, _, lead, *_ in two_sides(pair, 4, 36, rule):
            floor = max(Q(0), (base - x) / (4 * base - x))
            if (lead >= 0) != (q >= floor):
                raise ArithmeticError("Check failure threshold")
            results.append(
                [
                    round(z * 10**9)
                    for z in (
                        floor,
                        1 - floor / q,
                        1 - floor / volatile,
                        gain(x, base, 4, volatile),
                    )
                ]
            )
        answer[rule] = results
    return {
        "mean_time_weight": round(q * 10**9),
        "mean_weight": round(volatile * 10**9),
        "by_rule": answer,
    }


def substitution(pair):
    """Stress the common CES parameter. The borrowed income ratios use millionths."""
    result = {}
    for k in (4, 6, 10):
        result[str(k)] = {}
        for sigma in (
            Q(1, 3),
            Q(49, 100),
            Q(1, 2),
            Q(501, 1000),
            Q(502, 1000),
            Q(5025, 10000),
            Q(503, 1000),
            Q(51, 100),
            Q(52, 100),
            Q(2, 3),
            Q(1),
        ):
            gains = []
            for s, t in pair:
                _, _, factor, _ = scale(s, t, Q(k), sigma)
                b = (s + t) / 2
                v = gain(b * Q(factor, 10**6), b, k, D**36)
                if abs(v) <= Q(1, 10**6):
                    raise ArithmeticError("Sign sensitive to intermediate rounding")
                gains.append(round(v * 10**9))
            result[str(k)][str(sigma)] = gains
    return result


def compute():
    source = inputs()
    cases = {label: (s, t) for label, s, t in shares(source)}
    center = [cases[p + "11"] for p in ("US", "CN")]
    primary = quantities(4, 36, center)
    cert = {"basis": source}
    dispersion = []
    for h, location in enumerate(("US", "CN")):
        s, t = center[h]
        r = (s - 3 * t) / (s + t)
        first = [n for n in range(1, 75) if D**n < (r / (2 + r)) ** 2]
        slow = [k for k in range(2, 101) if not flags(center, k, 36, "open")[h]]
        dispersion.append(
            {
                "r": str(r),
                "threshold": str((r / (2 + r)) ** 2),
                "first_lag": min(first),
                "integers_without_entry": slow,
                "phase": str(s / (s - 2 * t)),
            }
        )
        for rule in RULES:
            state = primary[rule]["states"][h]
            sign = int(state[3] > 0)
            cert[location + "_" + rule] = [sign, abs(state[3]), state[4], state[5]]
    tab = {}
    for k in KLIST:
        tab[str(k)] = {
            rule: [round(r[3] * 10**9) for r in two_sides(center, k, 36, rule)] for rule in RULES
        }
    lags = {
        str(lag): {rule: flags(center, 4, lag, rule) for rule in RULES}
        for lag in (0, 12, 24, 32, 33, 34, 35, 36, 37, 40, 60)
    }
    grid = {}
    for rule in RULES:
        bucket = [0] * 3
        details = []
        for i, j in product(range(3), repeat=2):
            x = [cases[side + str(i) + str(j)] for side in ("US", "CN")]
            f = flags(x, 4, 36, rule)
            details.append(f)
            bucket[sum(f)] += 1
        grid[rule] = {"neither_one_both": bucket, "flags": details}
    gains = {}
    for d in (Q(4, 5), Q(9, 10), Q(19, 20), Q(99, 100)):
        gains[str(d)] = [round(r[3] * 10**9) for r in two_sides(center, 4, 36, "open", d)]
    cert["window"] = [k for k in range(2, 101) if not any(flags(center, k, 36, "open"))]
    cert["cash"] = [
        round((1 - D) * Q(4, 100) * 10**9),
        *[
            round(r[3] * 10**9 + (1 - D) * Q(4, 100) * 10**9)
            for r in two_sides(center, 4, 36, "open")
        ],
    ]
    cert["grid"] = sum((grid[rule]["neither_one_both"] for rule in RULES), [])
    m = primary["strategic"]["mix"]
    cert["delays"] = [*m["start_ppb"], m["any_ppb"], m["idle_milli"]]
    return {
        "columns": list(COLUMNS),
        "unit": "billionths of baseline world income",
        "order": ["US compute first", "China machine service first"],
        "at_four": primary,
        "outside": outside_options(center),
        "substitution": substitution(center),
        "uncertainty": uncertainty(center),
        "crossovers": dispersion,
        "scale": tab,
        "lags": lags,
        "claims": grid,
        "discount": gains,
        "certificates": cert,
    }


def sources(root):
    docs = read(LEDGER)["documents"]
    n = 0
    for name, rec in docs.items():
        f = root / "first-upgrade/work" / name
        if (
            f.stat().st_size != rec["bytes"]
            or hashlib.sha256(f.read_bytes()).hexdigest() != rec["sha256"]
        ):
            raise ValueError(f"Review {name}")
        anchors(f, rec, compact=True)
        n += len(rec["checks"])
    if (len(docs), n) != (3, 9):
        raise ValueError("Check the literature ledger")
    print("Matched three references and nine passages")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--root", type=Path)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--build", action="store_true")
    args = parser.parse_args()
    if args.root:
        sources(args.root)
    obj = compute()
    if args.build:
        OUT.write_text(json.dumps(obj, indent=2) + "\n")
    elif obj != read(OUT):
        raise ValueError("Revisit upgrade results")
    print("Three rollout rules, nine ownership pairs, two mixed probabilities and 11 certificates")


if __name__ == "__main__":
    main()
