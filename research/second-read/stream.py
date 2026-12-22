"""Sequential review decisions. Commit selected sets without exporting identifiers."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from random import Random

from reader_queue import encode, estimates, folds, read_pairs
from selection import BUDGET, ROOT, connect, freeze

HERE = Path(__file__).parent
ORDERS = 64
FEE = 0.05


def continuation(gains, horizon, slots):
    counts = Counter(gains)
    if not counts:
        raise ValueError("Missing training distribution")
    values = [[0.0] * (slots + 1)]
    for _ in range(horizon):
        old = values[-1]
        values.append(
            [0.0]
            + [
                sum(n * max(old[b], g + old[b - 1]) for g, n in counts.items()) / counts.total()
                for b in range(1, slots + 1)
            ]
        )
    return values


def online(sequence, predicted, values, slots):
    chosen = []
    for i, r in enumerate(sequence):
        if not slots:
            break
        future = values[len(sequence) - 1 - i]
        if predicted[r] > future[slots] - future[slots - 1] + 1e-10:
            chosen.append(r)
            slots -= 1
    return chosen


def prepare():
    with connect(ROOT) as db:
        rows, _, manifest = freeze(db)
        records = [encode(p) for p in read_pairs(db, rows)]
    choices = []
    digest = hashlib.sha256()
    for targets, training in folds(records):
        weights = dict.fromkeys(training, 1)
        predicted = {r: 3 * m + e - FEE for r, m, e in estimates(targets, training, weights)}
        gains = [3 * m + e - FEE for _, m, e in estimates(training, training, weights)]
        values = continuation(gains, len(targets), BUDGET)
        zeros = [[0.0] * (BUDGET + 1)] * len(targets)
        advance = sorted(
            (r for r in targets if predicted[r] > 1e-10), key=lambda r: (-predicted[r], r.order)
        )[:BUDGET]
        for seed in range(8490, 8490 + ORDERS):
            sequence = sorted(targets, key=lambda r: r.order)
            Random(seed).shuffle(sequence)
            selected = [online(sequence, predicted, v, BUDGET) for v in (zeros, values)] + [advance]
            digest.update(json.dumps([[r.order for r in rr] for rr in selected]).encode())
            choices.append(selected)
    lock = {
        "input": manifest["input_sha256"],
        "decisions": digest.hexdigest(),
        "protocol": hashlib.sha256((HERE / "stream-protocol.md").read_bytes()).hexdigest(),
        "script": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "orders": len(choices),
    }
    return lock, choices


def benefits(chosen):
    m = sum(r.miss for r in chosen)
    e = sum(r.extra for r in chosen)
    return (len(chosen), m, e, 3 * m + e - FEE * len(chosen))


def score(choices):
    rows = [[benefits(q) for q in selection] for selection in choices]
    delta = [b[-1] - a[-1] for a, b, _ in rows]
    gains = [sum(delta[i : i + ORDERS]) / ORDERS for i in range(0, len(rows), ORDERS)]
    totals = [
        [round(sum(col) / ORDERS, 4) for col in zip(*policy, strict=True)]
        for policy in zip(*rows, strict=True)
    ]
    return dict(
        totals=dict(zip(("immediate", "reserve", "advance"), totals, strict=True)),
        delta=round(sum(gains), 4),
        min_omit_one=round(sum(gains) - max(gains), 4),
        better=sum(x > 1e-9 for x in gains),
        worse=sum(x < -1e-9 for x in gains),
    )


if __name__ == "__main__":
    lock, choices = prepare()
    if sys.argv[1:] == ["--seal"]:
        print(json.dumps(lock, indent=2))
    elif lock == json.loads((HERE / "stream-lock.json").read_text()):
        print(json.dumps(score(choices), indent=2))
    else:
        raise SystemExit("Changed replay")
