"""Freeze calibration decisions without invoking the future evaluation."""

import hashlib
import json
import math
import random
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from fork import MASS, MISSING, REFERENCE, TICKS, frozen, joint, layouts

HERE = Path(__file__).resolve().parent
CALIBRATION = (1, 5, 15, 30)
BUDGET = (64, 512, 640, 2048)
DRAWS = 2000
LIMIT = Fraction(1, 100)


@dataclass(frozen=True)
class Context:
    weight: Fraction
    ticks: int
    # (negative branch, positive branch) counts by response action.
    ordinary: dict
    fallback: str


def contexts():
    policies = frozen()
    for layout in layouts(held=True):
        plan = policies[layout.key]["frozen"]["fixed"]
        actions = {p[0] for p in plan.values()}
        if len(actions) != 1:
            raise ValueError("Need a fixed view")
        view = next(iter(actions))
        rows = []
        if view != "stop":
            source = joint(layout, view, REFERENCE[1 if view == "side" else 0])
            for first, (_, response) in sorted(plan.items()):
                counts = {}
                for value, masses in source[first].items():
                    totals = counts.setdefault(response[value], [0, 0])
                    for j, mass in enumerate(masses):
                        totals[j] += mass
                n = sum(map(sum, counts.values()))
                rows.append(Context(Fraction(n, MASS), TICKS[view], counts, response[MISSING]))
            if sum(r.weight for r in rows) != 1:
                raise ValueError("Bad calibration mass")
        yield layout.key, rows


def actions(row, rate):
    """Conditional probabilities by final action and true branch."""
    p = Fraction(rate, 1000)
    n = sum(map(sum, row.ordinary.values()))
    result = {a: [Fraction(0), Fraction(0)] for a in ("negative", "positive", "unresolved")}
    for action, counts in row.ordinary.items():
        for i, value in enumerate(counts):
            w = Fraction(value, n)
            result[action][i] += w * (1 - p)
            result["unresolved"][i] += w * p / 2
            result[("negative", "positive")[i]][i] += w * p / 2
    return result


def mismatch(row, rate):
    return 1 - sum(actions(row, rate)[row.fallback])


def allowed(k, n):
    # Exact comparison avoids rounding the bound near a threshold.
    return k > 0 and 20 * k * 99**n <= 100**n


def bound(k, n):
    return -math.expm1(math.log(0.05 / k) / n) if k else 0


def panels(key, rows, rate, n):
    rng = random.Random(f"rare-v1/{key}/{rate}/{n}")
    return [mask(rng, (1 - float(mismatch(row, rate))) ** n) for row in rows]


def mask(rng, q):
    """Bit i is one exactly when panel i saw no response different from fallback."""
    return sum(1 << i for i in range(DRAWS) if rng.random() < q)


def seal():
    h = hashlib.sha256()
    groups = list(contexts())
    total = 0
    results = {}
    for key, rows in groups:
        for rate in CALIBRATION:
            for n in BUDGET:
                flags = panels(key, rows, rate, n)
                results[key, rate, n] = flags
                h.update(
                    json.dumps(
                        [key, rate, n, allowed(len(rows), n), [hex(f) for f in flags]]
                    ).encode()
                )
                total += len(flags) * DRAWS
    lock = dict(
        code=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        protocol=hashlib.sha256((HERE / "rare-protocol.md").read_bytes()).hexdigest(),
        settings=len(groups),
        panels_per_setting=DRAWS,
        context_decisions_per_rule=total,
        digest=h.hexdigest(),
    )
    return groups, results, lock


if __name__ == "__main__":
    print(json.dumps(seal()[2], indent=2))
