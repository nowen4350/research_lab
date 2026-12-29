"""How much can disjoint counts reveal about the adjusted grant score?"""

import argparse
import json
from itertools import accumulate, pairwise
from pathlib import Path
from random import Random

RESULTS = Path(__file__).with_name("grant-depth.json")


def width(group):
    """Worst remaining range after reporting the sum of the bits."""
    if not group:
        return 0
    v = sorted(group)
    return sum(abs(x - v[len(v) // 2]) for x in v)


def bands(values, maximum):
    """Minimum worst range for each budget, with a free unqueried class.

    A reported count costs one. Assign unqueried points to a fixed zero
    center. Insert a marked zero, then partition the sorted line. The
    segment containing this mark pays distances to zero, the others to
    their median. An empty free class corresponds to the mark alone.
    """
    if not values or not 0 <= maximum <= len(values):
        raise ValueError("Invalid count budget")
    v = sorted([0, *values])
    mark = v.index(0)
    n = len(v)
    prefix = list(accumulate(v, initial=0))

    def cost(i, j):
        m = mark if i <= mark < j else (i + j) // 2
        return (m - i) * v[m] - (prefix[m] - prefix[i]) + prefix[j] - prefix[m] - (j - m) * v[m]

    limit = sum(map(abs, v)) + 1
    paths = [0] + [limit] * n
    result = []
    for k in range(1, maximum + 2):
        paths = [limit] * k + [
            min(paths[i] + cost(i, j) for i in range(k - 1, j)) for j in range(k, n + 1)
        ]
        result.append(paths[n])
    return result


def single(values):
    """Best single count on one sign. Break ties in favor of fewer rows."""
    if not values or min(values) <= 0:
        raise ValueError("Expected positive magnitudes")
    v = sorted(values, reverse=True)
    best, size = max((sum(v[:k]) - width(v[:k]), -k) for k in range(1, len(v) + 1))
    # At a fixed center, include exactly those items with positive savings.
    # This piecewise-linear envelope can peak only at one of these knots.
    centers = {0, *v, *(2 * x for x in v)}
    bound = max(sum(max(0, x - abs(x - a)) for x in v) for a in centers)
    if bound != best:
        raise ValueError("Single count disagrees with its upper bound")
    return {"members": -size, "gain": best, "mass": sum(v)}


def witness(weights, low):
    """Search is only a convenience. A successful subset is checked exactly."""
    ordered = sorted(weights)
    if not ordered or ordered[0] <= 0:
        raise ValueError("Need strictly positive weights")
    other = ordered[1:]
    rng = Random(29)
    for _ in range(100):
        chosen = []
        balance = low
        for item in other:
            if balance + item <= 0:
                chosen.append(item)
                balance += item
        if balance <= 0 < balance + ordered[0]:
            return chosen
        rng.shuffle(other)
    raise ValueError("Found no witness for the smallest weight")


def compare(den, n, records, inert):
    """records contain one signed numerator, status and optional answer per movable grant."""
    if not (0 < len(records) <= n and all(0 < abs(c) < den for c, _, _ in records)):
        raise ValueError("Invalid conditional weights")
    if sum(c for c, _, _ in records):
        raise ValueError("Uniform reallocations changed the total granted")
    unknown = [(c, kind) for c, kind, x in records if x is None]
    known = sum(c * x for c, _, x in records if x is not None)
    v = [c for c, _ in unknown]
    pos = [c for c in v if c > 0]
    neg = [c for c in v if c < 0]
    # Zeros are missing responses with a forced grant status. This lower
    # bound alone suffices to show both unrestricted totals can be padded.
    if inert[1] < len(pos) or inert[0] < len(neg):
        raise ValueError("Not enough known inert rows for the broad-count comparison")
    weights = sorted(map(abs, v))
    low = known + sum(neg)
    pivot = witness(weights, low)
    count = min(8, len(weights))
    residual = bands(v, count)
    mass = sum(weights)
    table = {
        "first": n,
        "assignments": den,
        "movable": len(records),
        "unread": len(v),
        "unread_grants": len(pos),
        "inert_undelivered": list(inert),
        "minimum_score": low,
        "maximum_score": low + mass,
        "least_weight": min(weights),
        "witness_size": len(pivot),
        "witness_sum": sum(pivot),
        "undelivered": sum(k == "missing" for _, k in unknown),
        "undelivered_width": sum(abs(c) for c, k in unknown if k == "missing"),
        "remaining_by_count": residual,
        "grants": single(pos),
        "denials": single([-c for c in neg]),
        "remaining_two_outcomes": width(pos) + width(neg),
        "remaining_two_broad": width(pos + [0] * inert[1]) + width(neg + [0] * inert[0]),
        "remaining_by_item": [sum(weights[: len(v) - i]) for i in range(count + 1)],
        "read_for_half": next(
            k for k in range(len(v) + 1) if 2 * sum(weights[: len(v) - k]) <= mass
        ),
    }
    validate(table)
    return table, weights, pivot


def validate(table):
    n = table["unread"]
    low = table["minimum_score"]
    mass = table["maximum_score"] - low
    step = table["least_weight"]
    by_count = table["remaining_by_count"]
    by_item = table["remaining_by_item"]
    pos, neg = table["grants"], table["denials"]
    if not (
        0 < table["undelivered"] <= n <= table["movable"] <= table["first"]
        and 0 < step < table["assignments"]
        and 0 <= table["witness_size"] < n
        and 0 <= table["witness_sum"] <= mass - step
        and -step < low + table["witness_sum"] <= 0
        and 0 < table["undelivered_width"] <= mass
        and 0 <= table["remaining_two_outcomes"] <= table["remaining_two_broad"] == mass
        and len(by_count) == len(by_item) == 1 + min(n, 8)
        and len(by_count) >= 3
        and by_count[2] <= table["remaining_two_outcomes"]
        and 0 < pos["members"] <= table["unread_grants"]
        and 0 < neg["members"] <= n - table["unread_grants"]
        and pos["mass"] + neg["mass"] == mass
        and pos["gain"] + neg["gain"] == mass - by_count[2]
        and max(pos["gain"], neg["gain"]) == mass - by_count[1]
        and 2 * min(pos["gain"], neg["gain"]) >= max(pos["mass"], neg["mass"])
        and by_count[0] == by_item[0] == mass
        and all(a >= b >= 0 for vec in (by_count, by_item) for a, b in pairwise(vec))
        and all(x <= y for x, y in zip(by_count, by_item, strict=True))
    ):
        raise ValueError("Invalid endpoint, query budget or pivot")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--emit", action="store_true")
    args = parser.parse_args()
    if args.emit and not args.root:
        parser.error("--emit requires --root")
    if args.root:
        from grant_inputs import rebuild

        built = rebuild(args.root)
        if args.emit:
            print(json.dumps(built, indent=2))
            return
    expected = json.loads(RESULTS.read_text())
    if list(expected) != ["1", "2"] or (args.root and expected != built):
        raise ValueError("Grant audit changed")
    for key, table in expected.items():
        validate(table)
        print(
            f"List {key} checked {table['unread']} active unknowns, two endpoints and eight budgets"
        )


if __name__ == "__main__":
    main()
