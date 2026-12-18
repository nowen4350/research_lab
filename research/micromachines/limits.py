"""Minimize tracker time with separate limits on errors and unresolved decisions."""

import argparse
import json
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
from math import lcm, sumprod

import fork
from fork_scores import ACTIONS, describe, evaluate, mean

FILE = fork.HERE / "limits.json"
CORNERS = tuple(product((0, 2), repeat=2))
METRICS = ("wrong", "unresolved")


def shorten(plan):
    """Skip a purchase exactly when every possible reply leads to the same label."""
    result = {}
    for first, (action, replies) in plan.items():
        labels = set(replies.values())
        result[first] = ("stop", {"stop": labels.pop()}) if len(labels) == 1 else (action, replies)
    return result


def equivalent(cell, plan):
    """After a blank, x and y are equivalent if separation and missing rates match."""
    result = shorten(plan)
    action, replies = result[fork.MISSING]
    if action == "side" and cell.x == cell.y and cell.missing == 1:
        result[fork.MISSING] = ("frame", replies)
    return result


@dataclass
class Column:
    # One unit of probability followed by (wrong, unresolved) mass in each scenario.
    ticks: int
    counts: tuple
    plan: dict | None


def minimum_time(baseline, cheapest):
    """Exact revised simplex. Generate a new policy only if it improves the bound."""
    b = baseline.counts
    n = len(b)
    unit = [[F(i == j) for j in range(n)] for i in range(n)]
    # Initial feasible mixture assigns probability one to the baseline.
    basis = [baseline] + [Column(0, tuple(row), None) for row in unit[1:]]
    inverse = [row.copy() for row in unit]
    for i in range(1, n):
        inverse[i][0] = -F(b[i])

    for _ in range(1000):
        weights = [sumprod(row, b) for row in inverse]
        costs = [c.ticks for c in basis]
        dual = [sumprod(costs, col) for col in zip(*inverse, strict=True)]
        if min(weights) < 0:
            raise ValueError("Infeasible basis")
        # A positive dual means the slack on this limit can enter.
        index = next((i for i in range(1, n) if dual[i] > 0), None)
        if index is not None:
            entering = Column(0, tuple(unit[index]), None)
        else:
            prices = tuple(-v for v in dual[1:])
            entering = cheapest(prices)
            if entering.ticks >= sumprod(dual, entering.counts):
                mix = [
                    (w, c) for w, c in zip(weights, basis, strict=True) if w and c.plan is not None
                ]
                # The cheapest penalized plan gives a lower bound for every feasible mixture.
                bound = (
                    entering.ticks + sumprod(prices, entering.counts[1:]) - sumprod(prices, b[1:])
                )
                if sum(w for w, c in mix) != 1 or sum(w * c.ticks for w, c in mix) != bound:
                    raise ValueError("Mixture and lower bound disagree")
                if any(sum(w * c.counts[k] for w, c in mix) > b[k] for k in range(1, n)):
                    raise ValueError("Mixture exceeds a limit")
                return mix, prices, bound

        change = [sumprod(row, entering.counts) for row in inverse]
        # Perturb the slack capacities in order to break ties without cycling.
        leaving = min(
            (i for i in range(n) if change[i] > 0),
            key=lambda i: tuple(v / change[i] for v in (weights[i], *inverse[i][1:])),
        )
        pivot = [v / change[leaving] for v in inverse[leaving]]
        for i, step in enumerate(change):
            if i == leaving:
                inverse[i] = pivot
            elif step:
                inverse[i] = [x - step * y for x, y in zip(inverse[i], pivot, strict=True)]
        basis[leaving] = entering
    raise ValueError("Policy search did not converge")


def observations(cells):
    results = {}
    for cell in cells:
        frame = [fork.joint(cell, "frame", i) for i in range(3)]
        side = [fork.joint(cell, "side", i) for i in range(3)]
        results[cell.key] = {(r, s): (frame[r], side[s]) for r, s in fork.STRESS}
    return results


def score(signals, plan, rates):
    total = Counter()
    for key, setting in signals.items():
        total.update(evaluate(plan[key], *setting[rates]))
    return total


def column(signals, scenarios, plan):
    performance = [score(signals, plan, rates) for rates in scenarios]
    (ticks,) = {a["ticks"] for a in performance}
    return Column(ticks, (1, *(a[m] for a in performance for m in METRICS)), plan)


def alternatives(setting, scenarios):
    """Materialize the possible outcomes and their branch masses at each first reading."""
    pairs = [setting[rates] for rates in scenarios]
    for first in pairs[0][0]:
        prior = fork.marginal(pairs[0][0][first])
        choices = {}
        for action, rows in (
            ("stop", [{"stop": prior}] * len(pairs)),
            ("frame", [frame[first] for frame, _ in pairs]),
            ("side", [side[first] for _, side in pairs]),
        ):
            choices[action] = {
                outcome: tuple(row.get(outcome, (0, 0)) for row in rows)
                for outcome in sorted(set().union(*rows))
            }
        yield first, sum(prior), choices


def optimize(signals, scenarios, fixed):
    """A policy sees the layout and observations, never the true reuse rates."""
    if not signals or not scenarios:
        raise ValueError("No tracker settings or scenarios")
    tree = {k: list(alternatives(s, scenarios)) for k, s in signals.items()}

    def cheapest(prices):
        # Scale the prices once to rank all possible replies with integer arithmetic.
        scale = lcm(*(v.denominator for v in prices))
        wrong, unresolved = [tuple(int(v * scale) for v in prices[i::2]) for i in (0, 1)]
        plan = {}
        for key, readings in tree.items():
            plan[key] = {}
            for first, mass, choices in readings:
                options = {}
                for action, events in choices.items():
                    total = mass * fork.TICKS[action] * scale
                    replies = {}
                    for reply, weights in events.items():
                        negative, positive = zip(*weights, strict=True)
                        cost = (
                            sumprod(unresolved, negative) + sumprod(unresolved, positive),
                            sumprod(wrong, positive),
                            sumprod(wrong, negative),
                        )
                        best = min(cost)
                        replies[reply] = ACTIONS[cost.index(best)]
                        total += best
                    options[action] = (total, replies)
                purchase = min(options, key=lambda a: options[a][0])
                plan[key][first] = purchase, options[purchase][1]
        return column(signals, scenarios, plan)

    return minimum_time(column(signals, scenarios, fixed), cheapest)


def compare(signals, fixed, mix):
    """Replay a randomized policy while varying error correlation without refitting."""
    violations = []
    group_violations = []
    worst = Counter()
    changes = 0
    reference = None
    for rates in fork.STRESS:
        total = Counter()
        for key, setting in signals.items():
            budget = evaluate(fixed[key], *setting[rates])
            actual = Counter()
            for weight, plan in mix:
                row = evaluate(plan[key], *setting[rates])
                actual.update({m: weight * row[m] for m in (*METRICS, "ticks")})
            group_violations.append(any(actual[m] > budget[m] for m in METRICS))
            changes += any(actual[m] != budget[m] for m in METRICS)
            for m in METRICS:
                worst[m] = max(worst[m], actual[m] - budget[m])
            total.update(actual)
        if rates == fork.REFERENCE:
            reference = {m: mean(total[m], len(signals)) for m in (*METRICS, "ticks")}
        budget = score(signals, fixed, rates)
        if any(total[m] > budget[m] for m in METRICS):
            violations.append([r / 2 for r in rates])
    return {
        "reference": reference,
        "rates_exceeding_either_limit": violations,
        "setting_scenario_violations": sum(group_violations),
        "setting_scenarios_changed": changes,
        "largest_setting_increase": {m: mean(worst[m], 1) for m in METRICS},
    }


def separate(cells, signals, fixed):
    """Match each setting's exact lower bound with a two-step deterministic rule."""
    plan = {c.key: equivalent(c, fixed[c.key]) for c in cells}
    total = F()
    switched = 0
    for key, data in signals.items():
        _, _, bound = optimize({key: data}, CORNERS, {key: fixed[key]})
        fast = evaluate(plan[key], *data[fork.REFERENCE])
        if fast["ticks"] != bound:
            raise ValueError("Shortcut missed the per-setting minimum")
        switched += plan[key] != shorten(fixed[key])
        total += bound
    replay = compare(signals, fixed, [(1, plan)])
    if replay["setting_scenarios_changed"]:
        raise ValueError("Shortcut changed a setting's error or unresolved rate")
    return {
        **replay,
        "minimum_ticks": str(total / (len(signals) * fork.MASS)),
        "settings_switching_after_blank": switched,
    }


def counterexample():
    """An exploratory change to the prior and missingness defeats the shortcut."""
    cell = fork.Layout(1, 3, 1, 5)
    signals = observations([cell])
    fixed = {cell.key: fork.strategies(cell)["frozen"]["fixed"]}
    quick = {cell.key: equivalent(cell, fixed[cell.key])}
    mix, _, bound = optimize(signals, CORNERS, fixed)
    replay = compare(signals, fixed, [(w, c.plan) for w, c in mix])
    fast = score(signals, quick, fork.REFERENCE)
    if replay["setting_scenario_violations"] or fast["ticks"] <= bound:
        raise ValueError("Counterexample lost its advantage")
    return {
        "layout": cell.key,
        "shortcut": describe(fast, 1),
        "minimum_ticks": str(bound / fork.MASS),
        "plans_in_mixture": len(mix),
        **replay,
    }


def run():
    data = fork.frozen()
    cells = fork.layouts(True)
    signals = observations(cells)
    fixed = {k: p["frozen"]["fixed"] for k, p in data.items()}
    short = {k: shorten(plan) for k, plan in fixed.items()}
    base = score(signals, fixed, fork.REFERENCE)
    trimmed = score(signals, short, fork.REFERENCE)
    adaptive = {k: p["frozen"]["adaptive"] for k, p in data.items()}
    best = score(signals, adaptive, fork.REFERENCE)
    result = {
        "settings": len(signals),
        "scenarios": len(fork.STRESS),
        "fixed": describe(base, len(signals)),
        "adaptive": compare(signals, fixed, [(1, adaptive)]),
        "skip_unchanged": {
            **compare(signals, fixed, [(1, short)]),
            "first_decisions": sum(map(len, fixed.values())),
            "skipped": sum(
                short[k][q][0] != a for k, p in fixed.items() for q, (a, _) in p.items()
            ),
            "share_of_loss_saving": round(
                (base["loss"] - trimmed["loss"]) / (base["loss"] - best["loss"]), 6
            ),
        },
        "per_setting_all_rates": separate(cells, signals, fixed),
        "outside_grid": counterexample(),
    }
    for name, rates in (("reference_only", (fork.REFERENCE,)), ("all_rates", CORNERS)):
        mix, prices, bound = optimize(signals, rates, fixed)
        replay = compare(signals, fixed, [(w, c.plan) for w, c in mix])
        if name == "all_rates" and replay["rates_exceeding_either_limit"]:
            raise ValueError("An aggregate limit failed")
        result[name] = {
            **replay,
            "weights": [str(w) for w, c in mix],
            "prices": [
                {
                    "reuse": [r / 2 for r in scenario],
                    "wrong": str(prices[2 * i]),
                    "unresolved": str(prices[2 * i + 1]),
                }
                for i, scenario in enumerate(rates)
            ],
            "minimum_ticks": str(bound / (len(signals) * fork.MASS)),
        }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = run()
    if args.check:
        if result != json.loads(FILE.read_bytes()):
            raise ValueError("Tracker limit results changed")
        print(f"Verified time bounds and error limits in {result['settings']} settings.")
    else:
        print(json.dumps(result, indent=2))
