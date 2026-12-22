"""Evaluate the sealed table decisions and review queues."""

import json
import random
from collections import Counter, defaultdict
from statistics import quantiles

from table_checks import DEFAULT, HERE, call, priority, seal


def loss(y, p):
    return 0.25 if call(p) is None else float(call(p) != y)


def totals(ids, labels, scores, selected):
    result = Counter(
        dict(
            reviewed=0,
            correct=0,
            unresolved=0,
            false_support=0,
            false_contradiction=0,
            confident_wrong=0,
            fixed_confident=0,
            spoiled=0,
        )
    )
    for i in ids:
        y = labels[i]
        p, q = scores[i]
        if y not in (0, 1):
            raise ValueError("Unexpected reference")
        result["reviewed"] += i in selected
        pred = call(q if i in selected else p)
        bad = pred is not None and pred != y
        if pred is None:
            result["unresolved"] += 1
        elif not bad:
            result["correct"] += 1
        elif pred == 1:
            result["false_support"] += 1
        else:
            result["false_contradiction"] += 1
        result["spoiled"] += call(p) == y and bad
        result["confident_wrong"] += bad and max(p, 1 - p) >= 0.75
        result["fixed_confident"] += pred == y and max(p, 1 - p) >= 0.75 and call(p) != y
    wrong = result["false_support"] + result["false_contradiction"]
    if wrong + result["correct"] + result["unresolved"] != len(ids):
        raise ValueError("Incomplete score")
    result["loss"] = wrong + result["unresolved"] / 4
    return dict(result)


def resample(test, labels, scores, policies):
    clusters = defaultdict(list)
    for batch in test:
        for i, _, _ in batch.items:
            p, q = scores[i]
            saving = loss(labels[i], p) - loss(labels[i], q)
            clusters[batch.page].append(
                saving * ((i in policies["split"]) - (i in policies["uncertain"]))
            )
    blocks = [(len(v), sum(v)) for v in clusters.values()]
    rng = random.Random(182782)
    changes = []
    for _ in range(5000):
        sample = rng.choices(blocks, k=len(blocks))
        n, s = zip(*sample, strict=True)
        changes.append(sum(s) / sum(n))
    q = quantiles(changes, n=1000, method="inclusive")
    return [round(q[i], 7) for i in (24, 499, 974)]


def measure(path):
    lock, test, labels, scores, lists = seal(path)
    if lock != json.loads((HERE / "table-lock.json").read_bytes()):
        raise ValueError("Inputs or choices changed")

    def oracle(i):
        p, q = scores[i]
        return loss(labels[i], q) - loss(labels[i], p), priority(i, "oracle")

    chosen = {k: set(v) for k, v in lists.items() if k != "audit"}
    chosen.update(
        first=set(),
        all_rows=set(labels),
        oracle=set(sorted(labels, key=oracle)[: len(labels) // 5]),
    )
    results = {}
    for family in (None, 1, 2):
        ids = [i for b in test if family in (None, b.family) for i, _, _ in b.items]
        results[str(family or "all")] = {
            k: totals(ids, labels, scores, s) for k, s in chosen.items()
        }
    audit = lists["audit"]
    return dict(
        results=results,
        audit=dict(
            checked=len(audit), incorrect=sum(call(scores[i][0]) != labels[i] for i in audit)
        ),
        paired_savings=resample(test, labels, scores, chosen),
    )


if __name__ == "__main__":
    print(json.dumps(measure(DEFAULT), indent=2))
