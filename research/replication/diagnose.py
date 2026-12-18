"""Post-score checks. The fixed lists and pilot counts were not additional test sets."""

import argparse
import json
from collections import defaultdict
from fractions import Fraction as F
from itertools import combinations
from math import comb, lcm
from pathlib import Path

from forecast import HERE, freeze, prepare, read
from grade import actual_rates, evaluate, rounded, score
from packets import BUDGET, COST, COUNTS, allocations, draws, gain, high, predictive
from sites import ROOT


def changes(pilot, packet, rates, slots):
    """When the value policy switches, how often does the next estimate cross?"""
    weights = {task: draws(hits) for task, hits in pilot.items()}
    selections = allocations(weights, slots)
    groups = {}
    for k in COUNTS:
        group = defaultdict(F)
        for task, choices in selections.items():
            mass = F(weights[task][k], sum(weights[task])) * choices["value"][k]
            extra = draws(packet[task])
            switched = sum(extra[j] for j in COUNTS if high(k, 4) != high(k + j, 8))
            change = mass * F(switched, sum(extra))
            group["bought"] += mass
            group["changed"] += change
            group["predicted_gain"] += mass * gain(k)
            group["crossings"] += change * rates[task]
            group["realized_gain"] += change * (3 * rates[task] - 2) * (-1 if high(k, 4) else 1)
        if group["bought"]:
            changed = [j for j in COUNTS if high(k, 4) != high(k + j, 8)]
            mass = sum(predictive(k, j) for j in changed)
            expected = sum(predictive(k, j) * F(k + j + 1, 10) for j in changed)
            group["predicted_rate_when_changed"] = expected / mass if mass else None
            count = group.pop("crossings")
            group["rate_when_changed"] = count / group["changed"] if group["changed"] else None
            groups[str(k)] = dict(group)
    return groups


def fixed_lists(returns, slots, value_gain, fixed_gain):
    """Compare all full-budget fixed lists on the same records. Use integer comparisons."""
    if not 0 < slots <= len(returns):
        raise ValueError("Insufficient tasks for fixed lists")
    scale = lcm(*(v.denominator for v in [*returns, value_gain, fixed_gain]))
    units = [int(v * scale) for v in returns]
    value, fixed = int(value_gain * scale), int(fixed_gain * scale)
    good = better = positive = total = 0
    for subset in combinations(units, slots):
        net = sum(subset)
        total += net
        good += net >= fixed
        better += net > value
        positive += net > 0
    n = comb(len(units), slots)
    if total != sum(units) * comb(len(units) - 1, slots - 1):
        raise ValueError("Incomplete enumeration")
    return {"lists": n, "match_or_beat_fixed": good, "beat_value": better, "beat_stop": positive}


def diagnose(root):
    evaluate(root, verify=True)
    estimates, _, _ = freeze(root, verify=True)
    rates = actual_rates(read(root, "test")[0])
    pilot, _ = prepare(read(root, "pilot")[0])
    packet, _ = prepare(read(root, "packet")[0])
    scores = score(estimates, rates)
    by_count = changes(pilot, packet, rates, BUDGET)
    realized = sum(g["realized_gain"] for g in by_count.values())
    if realized - COST * BUDGET != scores["value"]["net_gain"]:
        raise ValueError("Switch accounting does not reproduce the main result")
    # A uniform draw buys each task with probability BUDGET / n. Undo this
    # probability to recover the benefit of always buying that one task.
    returns = []
    for task, policy in estimates.items():
        delta = policy["uniform"]["forecast_high"] - policy["stop"]["forecast_high"]
        returns.append(delta * (3 * rates[task] - 2) * len(rates) / BUDGET - COST)
    if sum(returns) * BUDGET / len(returns) != scores["uniform"]["net_gain"]:
        raise ValueError("Fixed-list mean differs from uniform")
    lists = fixed_lists(returns, BUDGET, scores["value"]["net_gain"], scores["fixed"]["net_gain"])
    return rounded({"switches_by_pilot_count": by_count, "fixed_lists": lists})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=ROOT)
    parser.add_argument("--check", action="store_true")
    options = parser.parse_args()
    result = diagnose(options.root)
    if options.check:
        if result != json.loads((HERE / "diagnostics.json").read_bytes()):
            raise SystemExit("Diagnostic results changed")
        print(f"Verified changes of decision and {result['fixed_lists']['lists']:,} fixed lists.")
    else:
        print(json.dumps(result, indent=2))
