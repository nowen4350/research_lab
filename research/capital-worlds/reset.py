"""Revalue a stock and separate purchase date from software activation under uncertainty."""

import argparse
import json
from fractions import Fraction as Q
from pathlib import Path

from fixed_accounts import HERE

from data.evidence import read

OUT = HERE / "reset.json"
ACTIONS = ("finish", "prepare", "wait")
DISCOUNT = Q(19, 20)
NEW = Q(1, 10)
OLD = 100
CAPITAL = 70


def repriced(stock, base, remaining):
    if not 0 <= stock <= base or not 0 <= remaining <= 1 or base == 0:
        raise ValueError("Revisit numerator or price")
    diff = (1 - remaining) * stock
    return [int(stock), int(base), str(diff), round(1000000 * diff / base)]


def scale():
    a = read(HERE / "repricing.json")["certificates"]
    us = read(HERE / "investment.json")["us"]
    _, s, i, d, base, _ = a["stocks"]
    spending, _, cfc, _ = a["new"]
    flow, _, fixed = us["year"][:3]
    return {
        str(p): {
            name: repriced(v, b, p)
            for name, v, b in [
                ("stock", s, base),
                ("prepackagedOnly", a["split"][0], base),
                ("ownOnly", a["split"][2], base),
                ("outside", a["coverage"][1], base),
                ("gross", i, spending),
                ("depreciation", d, cfc),
                ("net", i - d, spending - cfc),
                ("broad", flow, fixed),
            ]
        }
        for p in (Q(1), Q(1, 2), Q(1, 1000), Q(0))
    }


def evaluate(choices, now, early, late):
    """Each state gives weight and discounted value after purchasing the fast part."""
    if not choices or sum(q for q, x in choices) != 1 or any(q < 0 for q, x in choices) or late < 0:
        raise ValueError("Invalid law or penalty")
    prepared = sum(q * max(x, 0) for q, x in choices)
    wait = sum(q * max(x - late, 0) for q, x in choices)
    cap = sum(q * min(late, max(x, 0)) for q, x in choices)
    if prepared - wait != cap:
        raise ValueError("Capped option inequality")
    payouts = [now - early, prepared - early, wait]
    best = max(payouts)
    return {
        "actions": [a for a, v in zip(ACTIONS, payouts, strict=True) if v == best],
        "payoffs": list(map(str, payouts)),
        "ceiling": str(max(now, prepared) - wait),
        "premium": str(cap),
    }


def valuation(q, early=CAPITAL, lost=20, low=NEW, simplify=False):
    if not 0 <= q <= 1 or min(early, lost, low) < 0 or low > OLD:
        raise ValueError("Recheck the price law")
    # Complete now earns 30 now plus 160 discounted. Delay costs 60 plus lost output.
    gross = 30 - OLD + DISCOUNT * 160
    states = [(1 - q, DISCOUNT * (160 - OLD)), (q, DISCOUNT * (160 - low))]
    if simplify:
        states = [(1, sum(p * x for p, x in states))]
    return evaluate(states, gross, early, DISCOUNT * (60 + lost))


def cutoffs(early=CAPITAL, lost=20, low=NEW):
    x, y = [DISCOUNT * (160 - p) for p in (OLD, low)]
    d = 30 - OLD + DISCOUNT * 160
    k = DISCOUNT * (60 + lost)
    if not x < early < min(k, d) or max(k, d) >= y:
        raise ValueError("Two-point interior formula does not apply")
    start = (d - early) / (y - k)
    finish = (early - x) / (k - x)
    split = (d - x) / (y - x)
    trough = d - split * (y - k)
    return start, split, finish, trough


def scenario_grid():
    missed, regret = [], Q(0)
    decisions = dict.fromkeys(ACTIONS, 0)
    for i in range(1001):
        q = Q(i, 1000)
        actual = valuation(q)
        approx = valuation(q, simplify=True)
        (action,) = actual["actions"]
        decisions[action] += 1
        if set(approx["actions"]).isdisjoint(actual["actions"]):
            (chosen,) = approx["actions"]
            missed.append(i)
            pay = list(map(Q, actual["payoffs"]))
            regret = max(regret, max(pay) - pay[ACTIONS.index(chosen)])
    return {
        "actual": decisions,
        "wrong": [len(missed), min(missed), max(missed)],
        "maxLoss": str(regret),
    }


def pack(values):
    return [n for x in values for n in (Q(x).numerator, Q(x).denominator)]


def build():
    start, split, finish, trough = cutoffs()
    probes = [Q(0), start, split, Q(1, 2), finish, Q(1)]
    cert = read(HERE / "repricing.json")["certificates"]
    y = DISCOUNT * (160 - NEW)
    return {
        "deflation": scale(),
        "prices": [str(OLD), str(NEW)],
        "thresholds": list(map(str, cutoffs())),
        "probe": {str(q): valuation(q) for q in probes},
        "physical": {
            "noLead": valuation(1, lost=0),
            "free": valuation(1, low=0),
            "cheapFacility": valuation(split, early=60),
            "stillScarce": valuation(1, early=80),
        },
        "deterministicMean": valuation(Q(1, 2), simplify=True),
        "grid": scenario_grid(),
        "certificates": {
            "scenario": [30, 160, OLD, 1, 10, 19, 20, 70, 60, 20],
            "states": pack([82, 57, y, 76]),
            "switch": pack([start, split, finish, trough]),
            "capital": [*cert["stocks"], *cert["new"]],
        },
    }


def run():
    p = argparse.ArgumentParser(description=__doc__)
    m = p.add_mutually_exclusive_group(required=True)
    m.add_argument("--root", type=Path)
    m.add_argument("--check", action="store_true")
    m.add_argument("--build", action="store_true")
    args = p.parse_args()
    if args.root and not (args.root / "repricing/work").is_dir():
        raise ValueError("Run after the investment and repricing replays")
    data = build()
    if args.build:
        OUT.write_text(json.dumps(data, indent=2) + "\n")
    elif data != read(OUT):
        raise ValueError("Result changed")
    print("Four price levels and 1,001 beliefs with two information treatments")


if __name__ == "__main__":
    run()
