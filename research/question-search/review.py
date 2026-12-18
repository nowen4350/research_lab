"""Plan a review of nine missing relevance judgments. Public replay uses only aggregates."""

import argparse
import json
import os
from dataclasses import dataclass
from fractions import Fraction
from functools import cache
from math import factorial
from pathlib import Path

# Each bit is one missing binary judgment, shared across both methods for that case.
N = 9
EMPTY = (None,) * N
MODELS = ("independent_half", "independent_tenth", "shared_uniform_rate")


def difference(bits):
    """Question hits minus summary hits. See review.md for the aggregate reduction."""
    gain, shared_gain, loss, shared_loss = bits[5:]
    return 3 - sum(bits[:5]) + gain * (1 - shared_gain) - loss * (1 - shared_loss)


def weight(positives, model):
    """Integer mass per assignment, not per count of positives."""
    if model == "independent_half":
        return 1
    if model == "independent_tenth":
        return 9 ** (N - positives)
    if model == "shared_uniform_rate":
        return factorial(positives) * factorial(N - positives)
    raise ValueError("Unknown review model")


@dataclass(frozen=True)
class Plan:
    low: int
    high: int
    mass: int
    shortest: int = 0
    minimax: int = 0
    optimal_cost: int = 0
    random_cost: int = 0
    ask: int | None = None


def planner(model):
    """An exact decision tree. Stop only when every completion agrees on D > 0."""

    @cache
    def solve(state):
        open_bits = [i for i, v in enumerate(state) if v is None]
        if not open_bits:
            d = difference(state)
            return Plan(d, d, weight(sum(state), model))

        def branch(i, answer):
            return solve((*state[:i], answer, *state[i + 1 :]))

        choices = {i: (branch(i, 0), branch(i, 1)) for i in open_bits}
        left, right = choices[open_bits[0]]
        low, high = min(left.low, right.low), max(left.high, right.high)
        mass = left.mass + right.mass
        if low > 0 or high <= 0:
            return Plan(low, high, mass)
        # Accumulate over all consistent worlds. Random order also sums over
        # all permutations of remaining questions. Both policies stop early.
        cost, ask = min((a.optimal_cost + b.optimal_cost, i) for i, (a, b) in choices.items())
        return Plan(
            low,
            high,
            mass,
            shortest=1 + min(min(a.shortest, b.shortest) for a, b in choices.values()),
            minimax=1 + min(max(a.minimax, b.minimax) for a, b in choices.values()),
            optimal_cost=mass + cost,
            random_cost=mass * factorial(len(choices))
            + sum(a.random_cost + b.random_cost for a, b in choices.values()),
            ask=ask,
        )

    return solve


def summary(plan, n):
    return dict(
        possible_net=[plan.low, plan.high],
        shortest=plan.shortest,
        minimax=plan.minimax,
        expected_adaptive=str(Fraction(plan.optimal_cost, plan.mass)),
        expected_random=str(Fraction(plan.random_cost, plan.mass * factorial(n))),
        done=plan.ask is None,
    )


def reduction(rows, grades):
    """Bind the anonymous bits to the private pairs. Fail on any different structure."""
    from itertools import product

    from comparison import outcome

    def unresolved(ids, year, topic):
        side = outcome(ids, grades[year, topic])
        return set() if side.success else {(year, topic, p) for p in side.unknown}

    singles, gains, losses = [], [], []
    pairs = []
    for row in rows:
        year, topic = row["year"], row["topic"]
        labels = grades[year, topic]
        old, new = [row["orders"][m][:5] for m in ("summary", "question")]
        pairs.append((year, topic, old, new, labels))

        a, b = unresolved(old, year, topic), unresolved(new, year, topic)
        if a == b:
            continue
        if len(a) == 1 and not b:
            singles.extend(a)
        elif len(b) == 2 and a < b and len(a) == 1:
            gains.extend([*(b - a), *a])
        elif len(a) == 2 and b < a and len(b) == 1:
            losses.extend([*(a - b), *b])
        else:
            raise ValueError("Unexpected pattern of unjudged results")
    keys = sorted(singles) + gains + losses
    if (len(singles), len(gains), len(losses), len(set(keys))) != (5, 2, 2, N):
        raise ValueError("Review groups differ from the aggregate model")
    for bits in product((0, 1), repeat=N):
        assignment = dict(zip(keys, bits, strict=True))
        # Directly rescore each list. Neither the planner nor its reduction
        # enters this count. Unknowns that cancel can be held at zero.
        net = 0
        for y, t, old, new, g in pairs:
            net += any(g.get(p) == 2 or assignment.get((y, t, p)) for p in new)
            net -= any(g.get(p) == 2 or assignment.get((y, t, p)) for p in old)
        if net != difference(bits):
            raise ValueError("Anonymous model disagrees with the ranked lists")
    return keys


def answers(keys, records):
    state = [None] * len(keys)
    if not isinstance(records, list):
        raise ValueError("Review answers must be a list")
    for rec in records:
        fields = ("year", "topic", "pmc")
        if (
            not isinstance(rec, dict)
            or set(rec) != {*fields, "definite"}
            or any(type(rec[k]) is not int for k in fields)
            or type(rec["definite"]) is not bool
        ):
            raise ValueError("Expected three integer identifiers and a boolean definite")
        key = tuple(rec[k] for k in fields)
        if key not in keys or state[keys.index(key)] is not None:
            raise ValueError("Unknown or repeated review pair")
        state[keys.index(key)] = int(rec["definite"])
    return tuple(state)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", nargs=3, type=Path, metavar=("INPUTS", "PREDICTIONS", "GRADES"))
    parser.add_argument("--answers", type=Path, help="private follow-up judgments")
    parser.add_argument("--next", type=Path, help="new private JSON file for just one review")
    parser.add_argument("--model", choices=MODELS, default=MODELS[0], help="model for --next")
    args = parser.parse_args()
    state = EMPTY
    if args.verify:
        from commitment import frozen
        from materials import checked
        from score import GRADES, labels

        inputs, predictions, grades = args.verify
        rows, _ = frozen(inputs, predictions)
        checked(grades, GRADES)
        keys = reduction(rows, labels(grades))
        if args.answers:
            state = answers(keys, json.loads(args.answers.read_text()))
    elif args.answers or args.next:
        parser.error("Private review requires --verify")
    result = {}
    for model in MODELS:
        solve = planner(model)
        plan = solve(state)
        result[model] = summary(plan, state.count(None))
        solve.cache_clear()
        if args.next and model == args.model:
            if plan.ask is None:
                parser.error("Decision already settled. No further review needed.")
            y, t, p = keys[plan.ask]
            with args.next.open("x") as f:
                json.dump([dict(year=y, topic=t, pmc=p)], f, indent=2)
                f.write("\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
