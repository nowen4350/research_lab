"""Check every two-provider menu for four small buyers."""

from collections import Counter
from fractions import Fraction as Q
from itertools import product

import pytest
from host_slots import Assignment, bounds, expand, match
from priority_rents import bargain


def test_assignment():
    seen = 0
    for menus in product(((), (1,), (2,), (1, 2)), repeat=4):
        rows = list(zip("CCUU", menus, strict=True))
        for cap in (1, 2):
            allowed = [
                p
                for p in product(*[(0, *m) for m in menus])
                if all(n <= cap for j, n in Counter(p).items() if j)
            ]
            value = max(sum(j > 0 for j in p) for p in allowed)
            cs = [sum(j > 0 for j in p[:2]) for p in allowed if sum(j > 0 for j in p) == value]
            assert bounds(rows, cap) == [value, min(cs), max(cs), value - max(cs), value - min(cs)]
            seen += 1
    assert seen == 512


def test_reject():
    rows = [("U", (2,)), ("C", (2,))]
    for plan, cover in [((1, 0), ()), ((2, 2), (2,)), ((2, 0), ()), ((2,), ())]:
        with pytest.raises(ValueError):
            Assignment(plan, cover).check(rows, 1)
    with pytest.raises(ValueError):
        match(rows, 0)
    g = {"regions": ["unknown", "SG", "US", "rest", "CN"], "classes": [["C", [1, 2, 3, 4, 5], 1]]}
    assert expand(g, "outsideCS") == [("C", (3, 4))]
    assert expand(g, "outsideUS") == [("C", (2, 4, 5))]
    assert len(expand(g)[0][1]) == 5


def test_quota():
    count = 0
    for n, a, b in product(range(18), range(1, 12), range(1, 12)):
        r = bargain(n, a, b)
        split = [
            i
            for i in range(n + 1)
            if i * (a + b) ** 2 >= n * a**2 and (n - i) * (a + b) ** 2 >= n * b**2
        ]
        assert split == r["quotas"]
        if n:
            x, y = map(Q, r["efforts"])
            p, q = map(Q, r["fallback"])
            assert x / (x + y) * n * a - x == p and y / (x + y) * n * b - y == q
            for m in (Q(0), Q(1, 2), Q(1), Q(2)):
                assert m * x / (m * x + y) * n * a - m * x <= p
                assert m * y / (m * y + x) * n * b - m * y <= q
        assert (Q(r["transfer"]) == 0) == bool(split)
        count += 1
    assert count == 2178
    assert bargain(1, 1, 1)["transfer"] == "1/4"


def test_monotone_top_fallible_priority():
    rows = [("C", (1,)), ("C", (1,)), ("U", (1,)), ("U", (1,))]
    path = [bounds(rows, c) for c in range(1, 5)]
    assert [high - low for _, low, high, _, _ in path] == [1, 2, 1, 0]
    assert [x[0] for x in path] == [1, 2, 3, 4]
