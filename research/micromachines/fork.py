"""Precommit a branch decision after each available reading of a synthetic tracker."""

import argparse
import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCK = HERE / "fork-lock.json"
ERROR = dict(zip(range(-3, 4), (1, 6, 15, 20, 15, 6, 1), strict=True))
TICKS = {"stop": 0, "frame": 1, "side": 2}
REFERENCE = (1, 0)  # Reuse probabilities are in halves.
STRESS = tuple(product(range(3), repeat=2))
MISSING = "?"
MASS = 6 * 64 * 128 * 8 * 8


@dataclass(frozen=True, order=True)
class Layout:
    x: int
    y: int
    positive: int  # sixths
    missing: int  # side-view eighths

    @property
    def key(self):
        return f"{self.x}/{self.y}/{self.positive}/{self.missing}"


def layouts(held):
    def order(point):
        return hashlib.sha256(f"lab-fork/1/{point[0]}/{point[1]}".encode()).hexdigest()

    points = sorted((p for p in product(range(5), repeat=2) if sum(p)), key=order)
    subset = points[:8] if held else points[8:]
    return [Layout(x, y, p, q) for (x, y), p, q in product(subset, (3, 4), (1, 4))]


def joint(layout, view, reuse):
    """Masses by first reading, follow-up reading and branch, all with one denominator."""
    if view not in ("frame", "side") or reuse not in range(3):
        raise ValueError("Unknown measurement or reuse rate")
    distance, blank = (layout.x, 1) if view == "frame" else (layout.y, layout.missing)
    result = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for direction, prior in ((-1, 6 - layout.positive), (1, layout.positive)):
        for e, w in ERROR.items():
            first = str(direction * layout.x + e)
            for f, v in ERROR.items():
                # In the reuse component, the conditional error equals e with certainty.
                mass = prior * w * ((2 - reuse) * v + (64 * reuse if e == f else 0))
                if not mass:
                    continue
                other = str(direction * distance + f)
                b = int(direction == 1)
                result[first][other][b] += 7 * (8 - blank) * mass
                result[first][MISSING][b] += 7 * blank * mass
                result[MISSING][other][b] += (8 - blank) * mass
                result[MISSING][MISSING][b] += blank * mass
    if sum(sum(w) for events in result.values() for w in events.values()) != MASS:
        raise ValueError("Observation probabilities do not sum to one")
    return {key: dict(events) for key, events in result.items()}


def marginal(events):
    return tuple(map(sum, zip(*events.values(), strict=True)))


def decision(negative, positive):
    losses = {
        "unresolved": 25 * (negative + positive),
        "negative": 100 * positive,
        "positive": 100 * negative,
    }
    chosen = min(losses, key=losses.get)
    return chosen, losses[chosen]


def actions(frame, side):
    """Conditional risks multiplied by the common mass of the first reading."""
    rows = {}
    for first in frame:
        prior_mass = marginal(frame[first])
        if prior_mass != marginal(side[first]):
            raise ValueError("The two purchase options imply different first observations")
        immediate, loss = decision(*prior_mass)
        options = {"stop": (loss, {"stop": immediate})}
        for key, events in (("frame", frame[first]), ("side", side[first])):
            total = 2 * TICKS[key] * sum(prior_mass)
            replies = {}
            for reading, weights in events.items():
                replies[reading], risk = decision(*weights)
                total += risk
            options[key] = (total, replies)
        rows[first] = options
    return rows


def choose(rows, mode):
    """A fixed purchase may depend on the known layout, never on the first outcome."""
    if mode == "fixed":
        mode = min(TICKS, key=lambda action: sum(choices[action][0] for choices in rows.values()))
    plan = {}
    for first, options in rows.items():
        if mode == "unresolved":
            plan[first] = ("stop", {"stop": "unresolved"})
            continue
        if mode == "adaptive":
            action = min(options, key=lambda key: options[key][0])
        elif mode in TICKS:
            action = mode
        else:
            raise ValueError("Unknown policy")
        plan[first] = (action, options[action][1])
    return plan


def strategies(layout):
    frames = [joint(layout, "frame", i) for i in range(3)]
    sides = [joint(layout, "side", i) for i in range(3)]
    base = actions(frames[REFERENCE[0]], sides[REFERENCE[1]])
    rules = {
        name: choose(base, name)
        for name in ("unresolved", "stop", "frame", "side", "fixed", "adaptive")
    }
    oracle = {f"{r}/{s}": choose(actions(frames[r], sides[s]), "adaptive") for r, s in STRESS}
    rules["independent"] = oracle["0/0"]
    return {"frozen": rules, "informed": oracle}


def seal():
    cells = layouts(held=True)
    choices = {layout.key: strategies(layout) for layout in cells}
    counts = [
        plan for cell in choices.values() for family in cell.values() for plan in family.values()
    ]
    signature = {
        "code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "geometries": len({(g.x, g.y) for g in cells}),
        "settings": len(cells),
        "plans": len(counts),
        "first_decisions": sum(len(plan) for plan in counts),
        "terminal_decisions": sum(len(reply) for plan in counts for action, reply in plan.values()),
        "plan_sha256": hashlib.sha256(json.dumps(choices, sort_keys=True).encode()).hexdigest(),
    }
    if not counts or not signature["terminal_decisions"]:
        raise ValueError("No decisions to check")
    return choices, signature


def frozen():
    choices, signature = seal()
    if signature != json.loads(LOCK.read_bytes()):
        raise ValueError("A layout, policy, or calculation changed")
    return choices


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    if parser.parse_args().check:
        print(f"Verified branch decisions for {len(frozen())} held-out settings.")
    else:
        print(json.dumps(seal()[1], indent=2))
