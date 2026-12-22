"""Post-score decomposition and price sensitivity with the original assignments."""

import json
from collections import Counter

from table_checks import DEFAULT, HERE, call, seal


def transitions(labels, scores, selected):
    def outcome(y, p):
        answer = call(p)
        if answer is None:
            return "defer"
        return "correct" if answer == y else "wrong"

    counts = Counter()
    for i, y in labels.items():
        a, b = scores[i]
        tag = outcome(y, a) + "_to_" + outcome(y, b if i in selected else a)
        counts[tag] += 1
    return dict(sorted(counts.items()))


def prices(counts):
    result = {}
    for cost in (0.25, 0.5, 0.75, 1):
        loss = {}
        for name, r in counts.items():
            loss[name] = r["false_support"] + r["false_contradiction"] + cost * r["unresolved"]
        loss["defer"] = cost * sum(
            counts["first"][k]
            for k in ("false_support", "false_contradiction", "correct", "unresolved")
        )
        result[str(cost)] = loss
    return result


def run():
    lock, _, labels, scores, lists = seal(DEFAULT)
    if lock != json.loads((HERE / "table-lock.json").read_bytes()):
        raise ValueError("Changed ranking")
    existing = json.loads((HERE / "table-results.json").read_bytes())["results"]["all"]
    choices = {name: set(q) for name, q in lists.items() if name != "audit"}
    choices["all_rows"] = set(labels)
    return dict(
        initial_high=sum(max(p, 1 - p) >= 0.75 for p, q in scores.values()),
        counts={k: transitions(labels, scores, selected) for k, selected in choices.items()},
        losses=prices({k: v for k, v in existing.items() if k != "oracle"}),
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
