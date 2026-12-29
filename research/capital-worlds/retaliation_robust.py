"""Joint menu diagnostics and independent checks against raw item assignments."""

from collections import Counter, defaultdict
from itertools import combinations
from math import fsum

from retaliation_data import CN
from retaliation_inputs import LOCAL
from retaliation_lists import schedules
from retaliation_preference import objectives
from retaliation_scope import prepare


def national_check(schedule, tax, actual, roster):
    """Transfer line by line, independently of the grouped slot calculation."""
    items = defaultdict(set)
    for line in schedule:
        items[line[:6]].add(line)
    assigned = {k: t for t in tax for k in tax[t]}
    if len(assigned) != sum(map(len, tax.values())):
        raise ValueError("Ambiguous duty")
    out = set()
    for option in roster:
        removed = set(actual) - set(option)
        added = set(option) - set(actual)
        changes = defaultdict(set)
        for key in removed:
            for line in items[key]:
                changes[line[:2]].add(assigned.get(line))
        if any(len(s) != 1 or None in s for s in changes.values()):
            continue
        lost = Counter((k[:2], assigned[k]) for pos in removed for k in items[pos])
        extra = Counter((k[:2], next(iter(changes[k[:2]]))) for pos in added for k in items[pos])
        if extra == lost:
            out.add(option)
    return out


def direct_check(inputs, actual, alternatives, summary):
    """Check the main comparisons by arithmetic means and every family subset."""
    if not alternatives:
        return
    families = sorted({k[:4] for group in alternatives for k in group} - {k[:4] for k in actual})
    if len(families) > 15 or summary["families"] != len(families):
        raise ValueError("Check family count")

    def index(chosen):
        b = sum(inputs[k][0] for k in chosen)
        risk = fsum(inputs[k][0] * (inputs[k][1] / 1e8) for k in chosen)
        joint = fsum(inputs[k][0] * (inputs[k][1] / 1e8) * (inputs[k][2] / 1e8) for k in chosen)
        return b, risk, joint

    def mask(group):
        return frozenset(k[:4] for k in group).intersection(families)

    B, R, J = index(actual)
    choices = [(mask(x), index(x)) for x in alternatives]

    def bans(required):
        return next(
            n
            for n in range(len(families) + 1)
            for subset in combinations(families, n)
            if all(not x.isdisjoint(subset) for x in required)
        )

    for scale in ("share", "amount"):
        report = summary[scale]
        better = []
        for mode, a in (("loss", 0), ("half", 0.5), ("joint", 1)):
            gains = [
                (
                    m,
                    ((1 - a) * r + a * j) / (b if scale == "share" else B)
                    - ((1 - a) * R + a * J) / B,
                )
                for m, (b, r, j) in choices
            ]
            expected = report["fixed"][mode]
            winning = [m for m, gain in gains if gain > 1e-14]
            if len(winning) != expected["better"] or bans(set(winning)) != expected["exclude"]:
                raise ValueError("Direct comparison failed")
            if abs(10000 * max(0, max(g for _, g in gains)) - expected["bps"]) > 1e-7:
                raise ValueError("Incorrect gain")
            if mode != "half":
                better.append({i for i, (_, gain) in enumerate(gains) if gain > 1e-14})
        both = better[0] & better[1]
        if report["both"] != {"better": len(both), "exclude": bans({choices[i][0] for i in both})}:
            raise ValueError("Incorrect dominance or exclusions")


def extra(root, records, maps, rates):
    menus, scenarios = prepare(records, maps, rates)
    schedule = schedules(root / LOCAL)[CN]
    initial, national = {}, {}
    for key, (inputs, actual, options) in menus.items():
        tag = key.split("_")[1]
        taxes = {t: rates[tag + str(t)] for t in (10, 15)}
        if scenarios[key][:2] != (inputs, actual):
            raise ValueError("Menu changed")
        initial[key], national[key] = {}, {}
        for scope, choices in options.items():
            result = objectives(inputs, actual, choices)
            direct_check(inputs, actual, choices, result)
            initial[key][scope] = result
            subgroups = scenarios[key][2][scope]
            if national_check(schedule, taxes, actual, choices) != set(subgroups["slots"]):
                raise ValueError("National item audit failed")
            report = national[key][scope] = {}
            for label, subset in subgroups.items():
                item = objectives(inputs, actual, subset)
                direct_check(inputs, actual, subset, item)
                report[label] = item
    return initial, national, menus, scenarios
