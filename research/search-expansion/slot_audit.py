"""Post-score analysis of topic coverage and the separate contribution of references."""

import argparse
import json
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

from expand import digest
from score_expansion import HERE, compare, load_grades

sys.path.insert(0, str(HERE.parent / "question-search"))
try:
    import comparison
    import transfer_review
finally:
    sys.path.pop(0)


def limits(a, b, grades):
    low, high = comparison.compare([(a, b, grades)])["possible_net"]
    return dict(
        low=low,
        high=high,
        unresolved=int(low != high),
        potentially_decisive=len(comparison.influential(a, b, grades)),
    )


def review(lists, grades):
    labels = {(2020, t): g for t, g in grades.items()}
    rows = []
    for t in grades:
        row = lists[t]
        first = row["text"][:5]
        second = first[:4] + row["references"][80:81]
        rows.append(dict(year=2020, topic=t, orders=dict(summary=first, question=second)))
    net, blocks, _ = transfer_review.groups(rows, labels)
    plan = transfer_review.report(net, transfer_review.canonical(blocks))
    costs = {}
    for scenario in ("1/10", "1/2"):
        info = plan["orders"][scenario]
        costs[scenario] = dict(
            optimum=round(float(Fraction(info["replayed"][scenario]["mean"])), 3),
            uniform=round(float(Fraction(info["random_among_active"])), 3),
            worst=info["minimum_worst_case"],
        )
    return costs


def truncate(folder, out):
    rows = json.loads((folder / "rankings.json").read_bytes())
    for row in rows.values():
        row["references"] = row["text"][:80]
    with (out / "rankings.json").open("x") as f:
        json.dump(rows, f, sort_keys=True)


def audit(folder):
    lock = json.loads((HERE / "commitment.json").read_bytes())
    summary = json.loads((HERE / "results.json").read_bytes())

    def load(name, expected):
        data = (folder / name).read_bytes()
        if digest(data) != expected:
            raise ValueError("Wrong study file")
        return data

    grades = load_grades(load("grades.txt", summary["grades_sha256"]).decode())
    lists = json.loads(load("rankings.json", lock["rankings"]))
    five = json.loads(load("five.json", lock["five"]))
    reduced = json.loads((folder / "first80.json").read_bytes())
    totals = {k: Counter() for k in ("pool", "slot", "common", "truncate", "restore")}
    for t, g in grades.items():
        a, b = lists[t]["text"], lists[t]["references"]
        x, y = five[t]["text"]["ids"], five[t]["references"]["ids"]
        middle = reduced[t]["references"]["ids"]
        if reduced[t]["text"] != five[t]["text"] or not set(middle) <= set(a[:80]):
            raise ValueError("Unexpected 80 comparison")
        for k, left, right in [
            ("pool", a, b),
            ("slot", a[:5], a[:4] + b[80:81]),
            ("common", x, y),
            ("truncate", x, middle),
            ("restore", middle, y),
        ]:
            stats = compare(left, right, g, 2)
            totals[k].update(limits(left, right, g))
            totals[k].update({v: stats[v] for v in ("added_slots", "delta", "lower", "upper")})
    totals["review"] = review(lists, grades)
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--truncate", type=Path)
    args = parser.parse_args()
    if args.truncate:
        truncate(args.folder, args.truncate)
    else:
        print(json.dumps(audit(args.folder), indent=2))
