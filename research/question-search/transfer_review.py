"""Exactly plan the remaining binary reviews using only anonymous list overlaps."""

import argparse
import json
import os
from collections import Counter
from fractions import Fraction
from functools import cache
from itertools import product
from math import comb, factorial
from pathlib import Path

from comparison import influential, outcome
from review import answers

# Each triple counts summary-only, question-only and shared unknowns in a case.
# The initial net counts known hits, including those from the other 20 cases.
NET = 2
CASES = (
    (0, 1, 0),
    (0, 1, 2),
    (1, 0, 0),
    (1, 1, 0),
    (1, 1, 0),
    (1, 1, 2),
    (1, 1, 2),
    (1, 1, 4),
    (2, 0, 0),
    (2, 0, 0),
)
REFERENCE = Path(__file__).with_name("review-costs.json")
DENOMINATORS = (2, 10)


def split(a, b, shared):
    """Without shared papers each side is an independent OR. Equal lists cancel."""
    if not a + b:
        return ()
    if not shared and a and b:
        return ((a, 0, 0), (0, b, 0))
    return ((a, b, shared),)


def canonical(cases):
    return tuple(sorted(g for case in cases for g in split(*case)))


def bounds(net, blocks):
    return net - sum(a > 0 for a, b, s in blocks), net + sum(b > 0 for a, b, s in blocks)


def size(blocks):
    return sum(map(sum, blocks))


def reply(blocks, question, hit):
    """Update the constant and the remaining terms after one binary judgment."""
    group, side = question
    a, b, s = group
    rest = list(blocks)
    rest.remove(group)
    change = 0
    if not hit:
        left = list(group)
        left[side] -= 1
        rest.extend(split(*left))
    elif side == 0:
        # Summary now succeeds. A shared paper can still give question its own hit.
        change = -1
        rest.extend(split(0, b + s, 0))
    elif side == 1:
        change = 1
        rest.extend(split(a + s, 0, 0))
    # A shared hit makes both succeed, so the difference for that block vanishes.
    return change, tuple(sorted(rest))


class Planner:
    """Fill all unresolved margins together. A grade is definite with probability 1/d."""

    def __init__(self, d):
        if d not in DENOMINATORS:
            raise ValueError("Unknown grading model")
        self.d = d
        self.table = cache(self._table)

    def __call__(self, net, blocks):
        low, high = bounds(net, blocks)
        if low > 0 or high <= 0:
            return 0, 0, 0, None
        start, rows = self.table(blocks)
        return rows[net - start]

    def _table(self, blocks):
        low, high = bounds(0, blocks)
        # The range of observed margins still open is [1 - high, -low].
        start = 1 - high
        count = high - low
        if not count:
            return start, ()
        d, n = self.d, size(blocks)
        unit = d**n
        # Denominators are d**n for the adaptive rule and d**n * n! for random review.
        best = [(n + 1) * unit] * count
        worst = [n] * count
        random = [unit * factorial(n)] * count
        ask = [None] * count
        for group, times in Counter(blocks).items():
            for side, number in enumerate(group):
                if not number:
                    continue
                question = (group, side)
                cost = [unit] * count
                depth = [1] * count
                for value, weight in ((False, d - 1), (True, 1)):
                    delta, child = reply(blocks, question, value)
                    other, children = self.table(child)
                    k = size(child)
                    # Sum over the remaining answers made irrelevant by this one.
                    p = weight * d ** (n - 1 - k)
                    r = p * (factorial(n - 1) // factorial(k)) * times * number
                    # If a child is undecided its parent must be undecided too.
                    shift = other - start - delta
                    if children and not 0 <= shift <= count - len(children):
                        raise ValueError("Invalid child margin")
                    for i, (opt, rand, deep, _) in enumerate(children, shift):
                        cost[i] += p * opt
                        random[i] += r * rand
                        if deep >= depth[i]:
                            depth[i] = deep + 1
                for i in range(count):
                    if cost[i] < best[i]:
                        best[i] = cost[i]
                        ask[i] = question
                    if depth[i] < worst[i]:
                        worst[i] = depth[i]
        return start, tuple(zip(best, random, worst, ask, strict=True))


def completions(net, cases):
    """Count completed grades by number of matches and final margin, case by case."""
    totals = Counter({(0, net): 1})
    for a, b, s in cases:
        one = Counter()
        for bits in product((0, 1), repeat=a + b + s):
            old = any(bits[:a]) or any(bits[a + b :])
            new = any(bits[a:])
            one[sum(bits), new - old] += 1
        together = Counter()
        for (hits, t), w in totals.items():
            for (extra, change), weight in one.items():
                together[hits + extra, t + change] += w * weight
        totals = together
    result = Counter()
    for (hits, difference), count in totals.items():
        result[hits, difference > 0] += count
    return result


def paths(select, net, blocks):
    """Count answer sequences by length, matches and decision. No probability assumptions."""
    n = size(blocks)
    states = Counter({(net, blocks, 0): 1})
    stopped = Counter()
    for depth in range(n + 1):
        following = Counter()
        for (margin, active, hits), copies in states.items():
            ask = select(hits, depth)(margin, active)[3]
            if ask is None:
                low, high = bounds(margin, active)
                if low <= 0 < high:
                    raise ValueError("Premature stop")
                stopped[depth, hits, low > 0] += copies
            else:
                for value in (0, 1):
                    change, after = reply(active, ask, value)
                    following[margin + change, after, hits + value] += copies
        states = following

    # At a leaf any completion of the unread labels must yield the same sign.
    tally = Counter()
    for (k, hits, ahead), ways in stopped.items():
        for j in range(n - k + 1):
            tally[hits + j, ahead] += ways * comb(n - k, j)
    if states or sum(tally.values()) != 2**n or tally != completions(net, blocks):
        raise ValueError("Tree disagrees with full grading")
    return stopped


def costs(stopped, n, d, positive=0, total=0):
    """Weight terminal paths under a fixed rate or a common rate with uniform prior."""
    counts = [0] * (n + 1)
    for (k, hits, _), ways in stopped.items():
        if d is None:
            # Integrate p^(hits+prior successes) (1-p)^(misses+prior failures).
            weight = (
                factorial(positive + hits)
                * factorial(total - positive + k - hits)
                * (factorial(total + n + 1) // factorial(total + k + 1))
            )
        else:
            weight = (d - 1) ** (k - hits) * d ** (n - k)
        counts[k] += ways * weight
    mass = sum(counts)
    if d is not None and mass != d**n:
        raise ValueError("Missing paths")
    return {
        "mean": str(Fraction(sum(k * w for k, w in enumerate(counts)), mass)),
        "reviews_to_cover_90_percent": next(
            k for k in range(n + 1) if 10 * sum(counts[: k + 1]) >= 9 * mass
        ),
        "finish_within_14": str(Fraction(sum(counts[:15]), mass)),
        "worst": max(k for k, count in enumerate(counts) if count),
    }


def preferred(positive, total):
    """With equal prior odds the likelihood ratio for 1/2 over 1/10 is 5^n / 9^misses."""
    return 2 if 5**total > 9 ** (total - positive) else 10


def regret(orders):
    """Worst extra reads at the two rates for switching versus mixing at the outset."""

    def mean(rule, rate):
        return Fraction(orders[rule]["replayed"][rate]["mean"])

    a, b = "1/2", "1/10"
    x = mean(b, a) - mean(a, a)
    y = mean(a, b) - mean(b, b)
    update = max(mean("update", r) - mean(r, r) for r in (a, b))
    if min(x, y, update) < 0:
        raise ValueError("A replay beat the expected optimum")
    return {
        "best_fixed_mixture": str(x * y / (x + y) if x + y else 0),
        "update": str(update),
    }


def report(net, blocks, positive=0, total=0):
    low, high = bounds(net, blocks)
    n = size(blocks)
    result = {
        "possible_net": [low, high],
        "remaining_pairs": n,
        "done": low > 0 or high <= 0,
        "orders": {},
    }
    policies = {d: Planner(d) for d in DENOMINATORS}

    def rates(selector):
        stopped = paths(selector, net, blocks)
        return {
            **{f"1/{d}": costs(stopped, n, d) for d in DENOMINATORS},
            "shared_uniform": costs(stopped, n, None, positive, total),
        }

    def updating(hits, depth):
        return policies[preferred(positive + hits, total + depth)]

    for d, solve in policies.items():
        opt, rand, worst, ask = solve(net, blocks)
        scores = rates(lambda hits, depth, solve=solve: solve)
        if Fraction(scores[f"1/{d}"]["mean"]) != Fraction(opt, d**n):
            raise ValueError("Replayed cost disagrees with the optimum")
        result["orders"][f"1/{d}"] = {
            "first": [list(ask[0]), ask[1]] if ask else None,
            "minimum_worst_case": worst,
            "random_among_active": str(Fraction(rand, d**n * factorial(n))),
            "replayed": scores,
        }
    selected = f"1/{preferred(positive, total)}"
    result["orders"]["update"] = {
        "using": selected,
        "first": result["orders"][selected]["first"],
        "replayed": rates(updating),
    }
    result["worst_excess_over_known_rate"] = regret(result["orders"])
    for plan in policies.values():
        plan.table.cache_clear()
    return result


def groups(rows, grades):
    """Drop decided sides, split disjoint lists and keep a mapping to private keys."""
    net = 0
    raw = []
    active = {}
    for row in rows:
        year, topic = row["year"], row["topic"]
        a, b = (outcome(row["orders"][m][:5], grades[year, topic]) for m in ("summary", "question"))
        net += b.success - a.success
        old, new = (set() if side.success else side.unknown for side in (a, b))
        if old == new:
            continue
        pools = old - new, new - old, old & new
        counts = tuple(map(len, pools))
        raw.append(counts)
        for group in split(*counts):
            for i, amount in enumerate(group):
                if amount:
                    active.setdefault((group, i), []).extend((year, topic, p) for p in pools[i])
    return net, tuple(sorted(raw)), active


def check_lists(rows, grades, net, blocks):
    """Check complete grade counts directly from both original five-paper lists."""
    totals = Counter({(0, 0): 1})
    for row in rows:
        known = grades[row["year"], row["topic"]]
        old, new = (row["orders"][k][:5] for k in ("summary", "question"))
        keys = sorted(influential(old, new, known))
        here = Counter()
        for bits in product((0, 1), repeat=len(keys)):
            labels = known | {p: 2 * b for p, b in zip(keys, bits, strict=True)}
            delta = any(labels.get(p) == 2 for p in new) - any(labels.get(p) == 2 for p in old)
            here[sum(bits), delta] += 1
        following = Counter()
        for (n, v), copies in totals.items():
            for (m, u), ways in here.items():
                following[n + m, v + u] += copies * ways
        totals = following
    tally = Counter()
    for (hits, value), ways in totals.items():
        tally[hits, value > 0] += ways
    if not rows or tally != completions(net, blocks):
        raise ValueError("Overlap model disagrees with the original lists")


def bind(folder, records):
    from commitment import frozen
    from materials import checked
    from score import TRANSFER_GRADES, labels

    rows, _ = frozen(folder / "inputs", folder / "transfer" / "predictions.json", transfer=True)
    checked(folder / "grades", TRANSFER_GRADES)
    grades = labels(folder / "grades", (2016,))
    net, cases, active = groups(rows, grades)
    if (net, cases) != (NET, CASES):
        raise ValueError("Published overlap counts disagree with the frozen rankings")
    keys = sorted(k for pool in active.values() for k in pool)
    if len(set(keys)) != len(keys) or len(keys) != size(CASES):
        raise ValueError("Missing or repeated review pair")
    state = answers(keys, records)
    for (year, topic, paper), value in zip(keys, state, strict=True):
        if value is not None:
            grades[year, topic][paper] = 2 * value
    net, cases, active = groups(rows, grades)
    check_lists(rows, grades, net, canonical(cases))
    return net, cases, active


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", type=Path, metavar="RUN")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--answers", type=Path)
    parser.add_argument("--next", type=Path)
    parser.add_argument("--rate", choices=("1/2", "1/10", "update"), help="assumed rate for --next")
    args = parser.parse_args()
    if (args.answers or args.next) and not args.verify:
        parser.error("A private review needs --verify RUN")
    if args.check and (args.answers or args.next) or args.rate and not args.next:
        parser.error("Use --check only for the original calculation and --rate with --next")
    net, cases = NET, CASES
    records = []
    if args.verify:
        records = json.loads(args.answers.read_bytes()) if args.answers else []
        net, cases, active = bind(args.verify, records)
    result = report(net, canonical(cases), sum(r["definite"] for r in records), len(records))
    if args.next:
        ask = result["orders"][args.rate or "1/2"]["first"]
        if not ask:
            parser.error("The sign is settled. No next review.")
        y, t, p = min(active[tuple(ask[0]), ask[1]])
        with args.next.open("x") as f:
            json.dump([dict(year=y, topic=t, pmc=p)], f, indent=2)
            f.write("\n")
    if args.check:
        if result != json.loads(REFERENCE.read_bytes()):
            raise ValueError("Transfer review costs changed")
        print(f"Verified stopping costs for {size(cases)} pairs in {len(cases)} cases.")
    else:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
