"""Choose monitoring slots from schedules only. Use integer counts and exact losses."""

import argparse
import json
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path

from flights import DESTINATIONS, DIGEST, HERE, ROOT, SLOTS, TEST, TRAIN, digest, save

FEE = F(1, 20)
BUDGETED = ("value", "random", "near")
POLICIES = (*BUDGETED, "schedule", "wait", "alert", "all", "simple")


def rule(local, pooled):
    """Smooth eleven cells. Clear the common denominator before comparing actions."""
    scale = 2 * sum(pooled) + 11
    weights = [scale * n + 100 * (2 * total + 1) for n, total in zip(local, pooled, strict=True)]
    pairs = list(zip(weights[:10:2], weights[1:10:2], strict=True))
    ontime, late = sum(weights[:10:2]), sum(weights[1:10:2])
    blind = min(ontime, 3 * late)
    observed = sum(min(a, 3 * b) for a, b in pairs)
    return {
        "default": ontime < 3 * late,
        "response": [a < 3 * b for a, b in pairs],
        "gain": F(blind - observed, sum(weights)),
        "gap": abs(F(late, ontime + late) - F(1, 4)),
    }


def plan(counts, schedule):
    if not counts or not schedule:
        raise ValueError("Training and test inputs must both be nonempty")
    if any(
        len(row) != 11 or any(type(x) is not int or x < 0 for x in row) for row in counts.values()
    ):
        raise ValueError("Expected eleven nonnegative category counts")
    pooled = [sum(col) for col in zip(*counts.values(), strict=True)]
    if sum(pooled[:10]) == 0:
        raise ValueError("No observed training arrivals")
    rules = {c: rule(counts.get(c, [0] * 11), pooled) for c in set(schedule.values())}
    days = defaultdict(list)
    for key in schedule:
        days[key[:4]].append(key)
    reservations = {}
    for keys in days.values():
        slots = len(keys) // 4
        ties = {k: digest(f"transit/1/{k}".encode()) for k in keys}
        value = sorted(keys, key=lambda k: (-rules[schedule[k]]["gain"], ties[k]))
        near = sorted(keys, key=lambda k: (rules[schedule[k]]["gap"], ties[k]))
        selected, close = set(value[:slots]), set(near[:slots])
        for k in keys:
            reservations[k] = {
                "context": schedule[k],
                "value": k in selected,
                "near": k in close,
                "random": F(slots, len(keys)),
            }
    return {"rules": rules, "reservations": reservations}


def read(root, name):
    raw = (root / f"{name}.jsonl").read_bytes()
    rows = [json.loads(line) for line in raw.splitlines()]
    if not rows or len(dict(rows)) != len(rows):
        raise ValueError(f"Empty or duplicate {name} keys")
    return dict(rows), digest(raw)


def freeze(root, *, check=False):
    counts, fit_hash = read(root, "counts")
    schedule, schedule_hash = read(root, "schedule")
    if (
        len(schedule) != TEST
        or sum(map(sum, counts.values())) != TRAIN
        or {key.split("/")[2] for key in schedule} != set(DESTINATIONS)
    ):
        raise ValueError("Unexpected training or test coverage")
    predictions = plan(counts, schedule)
    if any(sum(row[p] for row in predictions["reservations"].values()) != SLOTS for p in BUDGETED):
        raise ValueError("Wrong number of reservations")
    raw = (
        json.dumps(predictions, default=str, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode()
    manifest = {
        "source_sha256": DIGEST,
        "counts_sha256": fit_hash,
        "schedule_sha256": schedule_hash,
        "predictions_sha256": digest(raw),
        "observations_sha256": json.loads((root / "seals.jsonl").read_bytes()),
        "policies": list(POLICIES),
        "scheduled": TEST,
        "slots": SLOTS,
        "fee": str(FEE),
    }
    path = root / "predictions.json"
    if check:
        if manifest != json.loads((HERE / "commitment.json").read_bytes()):
            raise ValueError("Inputs or predictions differ from the public commitment")
        if path.read_bytes() != raw:
            raise ValueError("Private predictions do not reproduce")
    else:
        save(path, raw)
    return predictions, manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=ROOT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    print(json.dumps(freeze(args.root, check=args.check)[1], indent=2))
