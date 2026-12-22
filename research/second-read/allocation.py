"""Explore whether a decision-specific queue transports to other readers and films."""

import argparse
import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from random import Random
from statistics import quantiles

from cxr_replay import read_pairs
from selection import BUDGET, ROOT, connect, freeze, tie

PENALTIES = (1, 3, 10)
COSTS = (0, 0.05, 0.2)


@dataclass(frozen=True)
class Record:
    reader: str
    film: int
    group: tuple
    cell: tuple
    order: str
    miss: int
    extra: int
    seconds: float


def encode(pair):
    r = pair.first
    calls = (r.human >= 0.5, r.ai >= 0.5)
    cell = (*calls, min(4, int(r.human * 5)), min(4, int(r.ai * 5)))
    change = int(pair.again >= 0.5) - int(calls[0])
    return Record(
        r.reader,
        r.film,
        calls,
        cell,
        tie(r.key),
        change if pair.positive else 0,
        0 if pair.positive else -change,
        pair.seconds,
    )


def folds(records):
    by_reader = defaultdict(list)
    for row in records:
        by_reader[row.reader].append(row)
    for reader, targets in by_reader.items():
        films = {r.film for r in targets}
        if len(films) != len(targets):
            raise ValueError("Repeated film in batch")
        training = [r for r in records if r.reader != reader and r.film not in films]
        yield targets, training


def estimates(targets, training, weight):
    cells = defaultdict(lambda: [0, 0, 0])
    for r in training:
        w = weight[r]
        if not w:
            continue
        for key in (r.group, r.cell):
            acc = cells[key]
            acc[0] += w
            acc[1] += r.miss * w
            acc[2] += r.extra * w
    for row in targets:
        n, a, b = cells[row.group]
        m, c, d = cells[row.cell]
        yield row, (c + 20 * a / (n + 20)) / (m + 20), (d + 20 * b / (n + 20)) / (m + 20)


def choose(predicted, penalty):
    queue = [(p * penalty + q, r) for r, p, q in predicted]
    return sorted(queue, key=lambda x: (-x[0], x[1].order))[:BUDGET]


def summarize(queue, penalty, cost):
    miss = sum(r.miss for r in queue)
    extra = sum(r.extra for r in queue)
    return dict(
        reads=len(queue),
        misses_saved=miss,
        extras_saved=extra,
        corrected=sum(r.miss + r.extra > 0 for r in queue),
        reversed=sum(r.miss + r.extra < 0 for r in queue),
        hours=round(sum(r.seconds for r in queue) / 3600, 3),
        net=round(penalty * miss + extra - cost * len(queue), 3),
    )


def point(splits, existing, weight):
    out = {}
    for penalty in PENALTIES:
        ranked = [
            item
            for targets, training in splits
            for item in choose(estimates(targets, training, weight), penalty)
        ]
        for cost in COSTS:
            options = {
                "none": [],
                **existing,
                "ten": [r for _, r in ranked],
                "optional": [r for value, r in ranked if value > cost],
            }
            out[f"{penalty}/{cost}"] = {
                k: summarize(rows, penalty, cost) for k, rows in options.items()
            }
    return out


def bootstrap(splits, existing, rows, draws):
    readers = sorted({r.reader for r in rows})
    films = sorted({r.film for r in rows})
    results = defaultdict(list)
    for i in range(draws):
        rng = Random(411733 + i)
        rw = Counter(rng.choices(readers, k=len(readers)))
        fw = Counter(rng.choices(films, k=len(films)))
        weight = {r: rw[r.reader] * fw[r.film] for r in rows}
        chosen = [
            r
            for targets, training in splits
            if rw[targets[0].reader]
            for _, r in choose(estimates(targets, training, weight), 3)
        ]

        def total(items, weight=weight):
            return sum(weight[r] * (3 * r.miss + r.extra) for r in items)

        gain = total(chosen)
        n = sum(weight.values())
        for k, v in existing.items():
            results[k].append((gain - total(v)) * len(rows) / n)

    def interval(samples):
        q = quantiles(samples, n=1000, method="inclusive")
        return [round(q[i], 2) for i in (24, 499, 974)]

    return {k: interval(v) for k, v in results.items()}


def run(root, draws):
    with connect(root) as db:
        rows, selected, manifest = freeze(db)
        pairs = read_pairs(db, rows)
    records = [encode(p) for p in pairs]
    splits = list(folds(records))
    existing = {
        name: [r for r in records if (r.reader, r.film) in keys] for name, keys in selected.items()
    }
    sizes = [len(train) for _, train in splits]
    return dict(
        input_sha256=manifest["input_sha256"],
        pairs=len(records),
        folds=len(splits),
        training_range=[min(sizes), max(sizes)],
        results=point(splits, existing, dict.fromkeys(records, 1)),
        draws=draws,
        increment_vs=bootstrap(splits, existing, records, draws),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draws", type=int, default=5000)
    args = parser.parse_args()
    if args.draws < 2:
        parser.error("Need at least two draws")
    print(json.dumps(run(ROOT, args.draws), indent=2))
