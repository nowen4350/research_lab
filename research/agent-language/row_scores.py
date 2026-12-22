"""Score sealed TabFact decisions with paired sampling of whole pages."""

import json
import random
from collections import Counter, defaultdict
from statistics import quantiles

from row_lookup import DEFAULT, HERE, frozen


def totals(items):
    n = len(items)
    mistakes = sum(a is not None and a != y for a, y in items)
    answered = sum(a is not None for a, _ in items)
    return dict(
        claims=n,
        answered=answered,
        wrong=mistakes,
        losses=[round(mistakes + c * (n - answered), 3) for c in (0.1, 0.25, 0.5)],
    )


def bootstrap(pages):
    rng = random.Random(273161)
    pairs = list(pages.values())
    draws = []
    for _ in range(5000):
        selected = rng.choices(pairs, k=len(pairs))
        saving, n = map(sum, zip(*selected, strict=True))
        draws.append(saving / n)
    q = quantiles(draws, n=1000, method="inclusive")
    return [round(q[i], 7) for i in (24, 499, 974)]


def score():
    lock, batches, labels, answers = frozen(DEFAULT)
    if lock != json.loads((HERE / "lookup-lock.json").read_bytes()):
        raise ValueError("Unsealed predictions")
    if not labels or answers.keys() != labels.keys() or set(labels.values()) != {0, 1}:
        raise ValueError("Incomplete labels")
    groups = defaultdict(list)
    pages = defaultdict(lambda: [0, 0])
    operations = Counter()
    for b in batches:
        for i, _, _ in b.items:
            op, check, first, second = answers[i]
            y = labels[i]
            for name, a in zip(
                ("defer", "lookup", "first", "second"), (None, check, first, second), strict=True
            ):
                groups[name].append((a, y))
                groups[name + str(b.family)].append((a, y))
                if check is not None:
                    groups["answered_" + name].append((a, y))
            if check is not None:
                groups["op_" + op].append((check, y))
                operations[op] += 1
                pages[b.page][0] += 0.25 - (check != y)
            pages[b.page][1] += 1
    return dict(
        results={k: totals(v) for k, v in sorted(groups.items())},
        operations=dict(operations),
        saving_per_claim=bootstrap(pages),
    )


if __name__ == "__main__":
    print(json.dumps(score(), indent=2))
