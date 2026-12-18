"""Score the sealed tracker choices as exact sums under nine shared-error scenarios."""

import argparse
import json
from collections import Counter, defaultdict
from fractions import Fraction as F

import fork

REFERENCE = fork.HERE / "fork-results.json"
ACTIONS = ("unresolved", "negative", "positive")


def evaluate(plan, frame, side):
    """Each first reading buys at most one view. Counts have denominator fork.MASS."""
    if plan.keys() != frame.keys() or plan.keys() != side.keys():
        raise ValueError("First readings do not match the plan")
    result = Counter()
    for first, (purchase, replies) in plan.items():
        if purchase == "stop":
            events = {"stop": fork.marginal(frame[first])}
        elif purchase == "frame":
            events = frame[first]
        elif purchase == "side":
            events = side[first]
        else:
            raise ValueError("Unknown purchase")
        for event, (negative, positive) in events.items():
            action = replies[event]
            if action not in ACTIONS:
                raise ValueError("Invalid terminal decision")
            mass = negative + positive
            result[purchase] += mass
            if purchase != "stop" and event == fork.MISSING:
                result["blank"] += mass
            if action == "unresolved":
                result["unresolved"] += mass
            elif action == "negative":
                result["wrong"] += positive
                result["correct"] += negative
            else:
                result["wrong"] += negative
                result["correct"] += positive
    if (
        result["wrong"] + result["correct"] + result["unresolved"] != fork.MASS
        or result["stop"] + result["frame"] + result["side"] != fork.MASS
    ):
        raise ValueError("Incomplete decisions")
    result["ticks"] = result["frame"] + 2 * result["side"]
    result["loss"] = 100 * result["wrong"] + 25 * result["unresolved"] + 2 * result["ticks"]
    return result


def mean(value, n):
    return round(float(F(value, fork.MASS * n)), 6)


def describe(weights, n):
    return {
        key: mean(weights[key], n)
        for key in ("loss", "correct", "wrong", "unresolved", "frame", "side", "blank", "ticks")
    }


def run(cells, plans):
    """Keep actual spending, missing results and operating errors separate."""
    if not cells or {g.key for g in cells} != plans.keys() or len(plans) != len(cells):
        raise ValueError("Empty or inconsistent layout set")
    totals = defaultdict(lambda: defaultdict(Counter))
    by_shape = defaultdict(lambda: defaultdict(int))
    group_size = Counter()
    for cell in cells:
        rules = plans[cell.key]
        frames = [fork.joint(cell, "frame", i) for i in range(3)]
        sides = [fork.joint(cell, "side", i) for i in range(3)]
        for r, s in fork.STRESS:
            informed = rules["informed"][f"{r}/{s}"]
            scores = {
                name: evaluate(plan, frames[r], sides[s])
                for name, plan in (rules["frozen"] | {"informed": informed}).items()
            }
            if scores["informed"]["loss"] != min(row["loss"] for row in scores.values()):
                raise ValueError("A frozen policy beat the model with known rates")
            for name, weights in scores.items():
                totals[r, s][name].update(weights)
            if (r, s) == fork.REFERENCE:
                if scores["adaptive"] != scores["informed"]:
                    raise ValueError("Reference planner changed")
                shape = f"{cell.x}/{cell.y}"
                group_size[shape] += 1
                for name in ("fixed", "adaptive", "frame", "side", "stop"):
                    by_shape[shape][name] += scores[name]["loss"]

    n = len(cells)
    gap = {
        rates: scores["fixed"]["loss"] - scores["adaptive"]["loss"]
        for rates, scores in totals.items()
    }
    worst = min(gap, key=gap.get)
    hit = 4 * gap[fork.REFERENCE] >= fork.MASS * n
    stable = gap[worst] >= -fork.MASS * n
    result = {
        "settings": n,
        "geometries": len(by_shape),
        "mass_per_setting": fork.MASS,
        "reference": {name: describe(w, n) for name, w in totals[fork.REFERENCE].items()},
        "geometry_loss": {
            key: {k: mean(v, group_size[key]) for k, v in group.items()}
            for key, group in sorted(by_shape.items())
        },
        "wins_over_fixed": sum(val["adaptive"] < val["fixed"] for val in by_shape.values()),
        "stress": [
            dict(
                frame_reuse=r / 2,
                side_reuse=s / 2,
                fixed=mean(totals[r, s]["fixed"]["loss"], n),
                adaptive=mean(totals[r, s]["adaptive"]["loss"], n),
                independent=mean(totals[r, s]["independent"]["loss"], n),
                informed=mean(totals[r, s]["informed"]["loss"], n),
                saving=mean(gap[r, s], n),
            )
            for r, s in fork.STRESS
        ],
        "reference_saving": mean(gap[fork.REFERENCE], n),
        "smallest_saving": mean(gap[worst], n),
        "worst_rates": [rate / 2 for rate in worst],
        "size_pass": hit,
        "stability_pass": stable,
        "passed": hit and stable,
    }
    return result


def example(x, y, first, r, s):
    """A conditional decision with equal prior probabilities and 1/8 missing per view."""
    cell = fork.Layout(x, y, 3, 1)
    if x == y == 0:
        raise ValueError("The two branches would coincide")
    frame, side = fork.joint(cell, "frame", r), fork.joint(cell, "side", s)
    options = fork.actions(frame, side)
    if first not in options:
        raise ValueError(f"First reading must be one of {sorted(options)}")
    mass = sum(fork.marginal(frame[first]))
    action, replies = fork.choose(options, "adaptive")[first]
    return dict(
        offsets=[x, y],
        first=first,
        frame_reuse=r / 2,
        side_reuse=s / 2,
        loss={k: float(F(v, mass)) for k, (v, _) in options[first].items()},
        purchase=action,
        replies=replies,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true")
    group.add_argument("--example", type=int, nargs=2, choices=range(5), metavar=("X", "Y"))
    parser.add_argument("--first", help="Initial integer signal (default 0), or ? for missing")
    parser.add_argument(
        "--reuse",
        type=float,
        nargs=2,
        choices=(0, 0.5, 1),
        metavar=("FRAME", "SIDE"),
    )
    args = parser.parse_args()
    if args.example:
        try:
            signal = "0" if args.first is None else args.first
            rates = fork.REFERENCE if args.reuse is None else tuple(int(2 * v) for v in args.reuse)
            out = example(*args.example, signal, *rates)
        except ValueError as err:
            parser.error(str(err))
    else:
        if args.first is not None or args.reuse is not None:
            parser.error("--first and --reuse require --example")
        out = run(fork.layouts(held=True), fork.frozen())
    if args.check:
        if out != json.loads(REFERENCE.read_bytes()):
            raise ValueError("Tracker results differ from the reference")
        print(f"Verified {out['settings']} settings and {len(out['stress'])} error scenarios.")
    else:
        print(json.dumps(out, indent=2))
