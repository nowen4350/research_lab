"""Independent check of grant allocation counts with the two indexes alone.

No fitted model, application PDF or graph routine is used by direct().
Force unanimous decisions, then branch on the least ambiguous margin.
"""

import argparse
import json
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations
from math import comb
from pathlib import Path

import numpy as np
from filing_download import pilot, public_id
from filing_inputs import HERE, checked, concordance, pages, tariff_lines
from filing_posts import requests


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit
        mask -= bit


def reduce_state(state, yes, no):
    """Propagate forced decisions. Record all added grants on this branch."""
    accepted = yes
    while True:
        if yes & no:
            return None, 0
        remaining = []
        add = drop = 0
        for members, g in state:
            g -= (members & yes).bit_count()
            undecided = members & ~(yes | no)
            n = undecided.bit_count()
            if not 0 <= g <= n:
                return None, 0
            if g == 0:
                drop |= undecided
            elif g == n:
                add |= undecided
            else:
                remaining.append((undecided, g))
        if not (add | drop):
            return tuple(sorted(remaining)), accepted
        accepted |= add
        if len(remaining) >= len(state):
            raise ValueError("Forced decisions did not reduce the remaining constraints")
        state, yes, no = remaining, add, drop


def direct(edges):
    if (
        not edges
        or len({(a, b) for a, b, _ in edges}) != len(edges)
        or any(g not in (0, 1) for _, _, g in edges)
    ):
        raise ValueError("Expected first grants or denials")
    # Strip forced observations before allocating the marginal-count vector.
    edges = sorted(edges)
    while True:
        orders = defaultdict(set)
        for a, b, g in edges:
            orders[0, a].add(g)
            orders[1, b].add(g)
        mixed = [(a, b, g) for a, b, g in edges if len(orders[0, a]) == len(orders[1, b]) == 2]
        if len(mixed) == len(edges):
            break
        edges = mixed
    active = defaultdict(int)
    targets = Counter()
    for j, (a, b, g) in enumerate(edges):
        for v in ((0, a), (1, b)):
            active[v] |= 1 << j
            targets[v] += g

    @lru_cache(maxsize=28000)
    def count(state):
        tickets = np.zeros(len(edges), dtype=np.int64)
        if not state:
            return 1, tickets
        mask, g = min(state, key=lambda r: (comb(r[0].bit_count(), r[1]), r[0]))
        total = 0
        for choice in combinations(bits(mask), g):
            yes = sum(choice)
            rest, accepted = reduce_state(state, yes, mask - yes)
            if rest is None:
                continue
            n, subtotal = count(rest)
            total += n
            if total >= 2**63:
                raise OverflowError("Grant count exceeds this independent check")
            tickets += subtotal
            for bit in bits(accepted):
                tickets[bit.bit_length() - 1] += n
        return total, tickets

    start = tuple((m, targets[v]) for v, m in active.items())
    total, included = count(start)
    count.cache_clear()
    free = {(a, b): int(q) for (a, b, _), q in zip(edges, included, strict=True) if 0 < q < total}
    return total, free


def main():
    from filing_support import exact_partition, mobile

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(".local"))
    root = parser.parse_args().root
    actions = tariff_lines({j: pages(root, f"action{j}") for j in (1, 2)})
    schedule = concordance(checked(root, "IMDB1804.ZIP"))
    expected = json.loads((HERE / "filing-pooling.json").read_text())["support"]
    for j in (1, 2):
        eligible = {c for c in schedule if c[:8] in actions[j]}
        first = {}
        for p in sorted(requests(root, j, decisions=True), key=lambda p: (p.day, p.doc)):
            if p.code in eligible:
                first.setdefault(p.pair, p)
        example = pilot(root, j)
        data = [(p.name, p.code, p.label) for p in first.values() if public_id(j, p) != example]
        count, frequency = direct(data)
        free = mobile([(a, b, g, 0) for a, b, g in data])
        number, times = exact_partition(free, marginals=True)
        projected = {(a, b): z for (a, b, _, _), z in zip(free, times, strict=True)}
        table = expected[str(j)]["attempts"]
        if (
            not frequency
            or number != count
            or frequency != projected
            or len(data) != table["n"]
            or len(frequency) != table["mutable"]
            or str(count) != table["conditional"]["allocations"]
        ):
            raise ValueError(f"List {j} grant support disagreement")
        print(
            f"List {j} verified {len(data)} first applications, "
            f"{count} assignments, {len(frequency)} movable decisions"
        )


if __name__ == "__main__":
    main()
