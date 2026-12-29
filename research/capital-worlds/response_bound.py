"""Certify a bound on every uniform-cost bargaining score, including saturation."""

import argparse
import json
from collections import defaultdict
from fractions import Fraction
from math import lcm
from pathlib import Path

S = 10**12
RESULTS = Path(__file__).with_name("response-bound.json")


def envelope(pair, high, lo, hi, *, padded=True):
    """Lines intercept + slope * price. Any potential nonloss must pass one.

    Low response uses x=.4/H and price=5*S*R*x. High response uses x=H/.4
    and price=5*S*R. Bounds on x are integer multiples of 1/S. c is the
    difference in control plus net. High intercepts scale the pair by x.
    """
    c, a, b, u, v, _ = pair
    if padded:
        # Each control gets half a nanounit for input rounding and another
        # half for a possible output tie. Net and vulnerability get a full
        # unit of the last decimal. The derivative in net is at least .6.
        c, a, b = c + 2002, a + 1, b - 1
        us, vs = (u - 1, u + 1), (v - 1, v + 1)
    else:
        us, vs = (u,), (v,)
    for i in us:
        for j in vs:
            if not high:
                d = 2 * (a * i - b * j)
                yield 5 * S * S * c - min(lo * d, hi * d), (i - j) * S
                continue
            for t in (lo, hi, i, j):
                if not lo <= t <= hi:
                    continue
                if t == 0:
                    # The positive right limit after division by x, never
                    # an artificial tie from multiplying by zero.
                    yield 5 * c - 2 * (a - b), 0
                else:
                    r, s = min(t, i), min(t, j)
                    yield 5 * c * t - 2 * (a * r - b * s), r - s


def ceiling(pairs, high, lo, hi, *, padded=True):
    """Maximize the total weight of possibly correct comparisons.

    Each pair can choose a different favorable cost parameter within
    this cell. All must share the transformed reward. Ties count in full.
    """
    if not pairs or not 0 <= lo <= hi <= S:
        raise ValueError("Empty or invalid cell")
    covered = 0
    starts = defaultdict(int)
    ends = defaultdict(int)
    for pair in pairs:
        w = pair[-1]
        rising = falling = None
        for intercept, slope in envelope(pair, high, lo, hi, padded=padded):
            if slope >= 0 and intercept >= 0:
                covered += w
                break
            if slope <= 0 and intercept < 0:
                continue
            if slope > 0:
                at = Fraction(-intercept, slope)
                rising = min(at, rising) if rising is not None else at
            else:
                at = Fraction(intercept, -slope)
                falling = max(at, falling) if falling is not None else at
        else:
            if falling is not None:
                covered += w
            if rising is not None and falling is not None and rising <= falling:
                continue
            if rising is not None:
                starts[rising] += w
            if falling is not None:
                ends[falling] += w
    best = covered
    for price in sorted(starts.keys() | ends.keys()):
        covered += starts[price]
        best = max(best, covered)
        covered -= ends[price]
    return best


def certificate(pairs, scale, target):
    """Bisect both compact ranges until a dyadic cover certifies the target."""
    pending = [(high, int(high), S, 0) for high in (False, True)]
    leaves = []
    while pending:
        high, lo, hi, depth = pending.pop()
        bound = ceiling(pairs, high, lo, hi)
        if bound <= scale * target:
            leaves.append([int(high), lo, hi, bound])
            continue
        if depth >= 12 or len(leaves) > 512:
            raise ValueError(f"No certificate in budget at {high} {lo} {hi} {bound / scale}")
        mid = (lo + hi) // 2
        pending.extend([(high, lo, mid, depth + 1), (high, mid, hi, depth + 1)])
    return sorted(leaves)


def grid(x):
    value = Fraction(str(x)) * S
    if value.denominator != 1:
        raise ValueError("Off the frozen decimal grid")
    return int(value)


def comparisons(groups):
    counts = [sum(y for y, r in g) * sum(not y for y, r in g) for g in groups]
    if not counts or min(counts) <= 0:
        raise ValueError("Need selected and unselected products in every chapter")
    common = lcm(*counts)
    result = []
    ids = set()
    for g, n in zip(groups, counts, strict=True):
        selected, omitted = [], []
        for y, r in g:
            if r["hs"] in ids:
                raise ValueError("Duplicated product")
            ids.add(r["hs"])
            net, v = grid(r["net"]), grid(r["v"])
            if not 1 < v < S - 1:
                raise ValueError("Vulnerability too close to a boundary")
            entry = grid(r["scores"]["control"]) + net, net, v
            (selected if y else omitted).append(entry)
        result.extend(
            (x - y, a, b, u, v, common // n) for x, a, u in selected for y, b, v in omitted
        )
    return result, common * len(counts)


def attained(pairs, h, reward):
    """Exact feasible numerator, doubled for half-credit ties."""
    if h <= 0 or reward < 0:
        raise ValueError("Invalid uniform support or reward")
    terms = {}
    for _, a, b, u, v, _ in pairs:
        for net, risk in ((a, u), (b, v)):
            if (net, risk) not in terms:
                q = min(1, Fraction(2 * risk, 5 * S) / h)
                terms[net, risk] = q * (reward * S - Fraction(2 * net, 5))
    result = 0
    for c, a, b, u, v, w in pairs:
        d = c + terms[a, u] - terms[b, v]
        result += w * ((d > 0) + (d >= 0))
    return result


def baseline(groups, rule):
    total = 0
    for group in groups:
        yes = [r["scores"][rule] for y, r in group if y]
        no = [r["scores"][rule] for y, r in group if not y]
        total += Fraction(sum((a > b) + (a >= b) for a in yes for b in no), 2 * len(yes) * len(no))
    return total / len(groups)


def solve(groups, rule, h, r, target):
    pairs, scale = comparisons(groups)
    leaves = certificate(pairs, scale, target)
    return {
        "chapters": len(groups),
        "pairs": len(pairs),
        "control": rule,
        "reference": str(baseline(groups, rule)),
        "published_game": str(baseline(groups, "game")),
        "h": str(h),
        "reward": str(r),
        "witness": str(Fraction(attained(pairs, h, r), 2 * scale)),
        "upper": str(Fraction(max(leaf[3] for leaf in leaves), scale)),
        "mass": scale,
        "cells": leaves,
    }


def cliff(groups, rule, cutoff, *, relief):
    """A shared known cost chosen *after* looking at the results. Exact ties."""

    def grade(row):
        n = grid(row["net"])
        q = grid(row["v"]) >= cutoff
        return 10 * (grid(row["scores"]["control"]) + n) + q * (25 * S - (4 * n if relief else 0))

    scores = []
    gains = []
    for g in groups:
        selected = [grade(r) for y, r in g if y]
        omitted = [grade(r) for y, r in g if not y]
        score = Fraction(
            sum((a > b) + (a >= b) for a in selected for b in omitted),
            2 * len(selected) * len(omitted),
        )
        scores.append(score)
        gains.append(score - baseline([g], rule))
    return {
        "score": str(sum(scores) / len(groups)),
        "worst_deletion": str((sum(gains) - max(gains)) / (len(groups) - 1)),
        "best_deletion": str((sum(gains) - min(gains)) / (len(groups) - 1)),
    }


def run(records, maps):
    from retaliation_score import join, menu

    results = {}
    for case, rule, h, r, goal in (
        ("both", "control", Fraction(1, 4), Fraction(51, 50), Fraction(6287, 10000)),
        ("canada", "static", Fraction(10**7), Fraction(0), Fraction(7032, 10000)),
    ):
        chapters = defaultdict(list)
        for row in menu(join(records, maps, case), case):
            chapters[row["chapter"]].append((row["chosen"], row))
        groups = [g for g in chapters.values() if 0 < sum(y for y, _ in g) < len(g)]
        result = solve(groups, rule, h, r, goal)
        result["step"] = cliff(groups, rule, 284 * S // 1000, relief=True)
        result["bonus_only"] = cliff(groups, rule, 284 * S // 1000, relief=False)
        result["nearby"] = cliff(groups, rule, 285 * S // 1000, relief=True)
        results[case] = result
    return results


def validate(result):
    original = json.loads(RESULTS.with_name("retaliation-choice.json").read_bytes())["composition"][
        "2023"
    ]
    if set(result) != {"both", "canada"}:
        raise ValueError("Need both markets")
    for case, row in result.items():
        prior = original[case]["sales"]
        scale = row["mass"]
        if (
            row["control"] != prior["best"]
            or row["chapters"] != prior["chapters"]
            or row["pairs"] != prior["pairs"]
            or round(float(Fraction(row["published_game"])), 7) != prior["macro"]["game"]
            or round(float(Fraction(row["reference"])), 7) != prior["macro"][row["control"]]
        ):
            raise ValueError("Original menu or scores changed")
        if not (scale > 0 and Fraction(row["h"]) > 0 and Fraction(row["reward"]) >= 0):
            raise ValueError("Invalid witness or comparison weights")
        end = [0, 1]
        for high, lo, hi, score in row["cells"]:
            if high not in (0, 1) or not end[high] == lo < hi <= S or not 0 <= score <= scale:
                raise ValueError("Invalid cell cover or mass")
            end[high] = hi
        top = Fraction(max(c[-1] for c in row["cells"]), scale)
        if end != [S, S] or top != Fraction(row["upper"]) or top < Fraction(row["witness"]):
            raise ValueError("Incomplete certificate")
        gap = top - Fraction(row["reference"])
        if gap >= (0 if case == "both" else Fraction(1, 10000)):
            raise ValueError("Claimed maximum gain fails")
        ref = Fraction(row["reference"])
        step = Fraction(row["step"]["score"])
        alt = Fraction(row["bonus_only"]["score"])
        if case == "both":
            if not (
                max(alt, Fraction(row["nearby"]["score"])) < ref < step < ref + Fraction(1, 50)
                and Fraction(row["step"]["worst_deletion"]) < 0
            ):
                raise ValueError("The point-mass reversal no longer holds")
        elif not (step < ref < alt):
            raise ValueError("The counterexample changed in Canada")
        print(
            case,
            len(row["cells"]),
            "cells",
            row["pairs"],
            "pairs",
            "gain at most",
            format(float(gap), ".8f"),
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--emit", action="store_true")
    args = parser.parse_args()
    if args.emit and not args.root:
        parser.error("--emit needs --root")
    if args.root:
        from retaliation_lists import orders
        from retaliation_predict import commit, verify_lock

        stamp, records = commit(args.root)
        verify_lock(stamp, records)
        maps, _ = orders(args.root)
        built = run(records, maps)
        if args.emit:
            print(json.dumps(built, indent=2))
            return
    published = json.loads(RESULTS.read_bytes())
    if args.root and built != published:
        raise ValueError("Response certificate changed")
    validate(published)


if __name__ == "__main__":
    main()
