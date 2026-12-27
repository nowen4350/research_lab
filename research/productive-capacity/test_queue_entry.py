"""Independent best responses, bounds and project outcomes."""

import json
from fractions import Fraction as Q
from itertools import combinations, product

import pytest
from queue_entry import INPUTS, capacity, capped_range, check_scores, counts, finished, priority


def test_small_games():
    cases = 0
    for h, m, c, v, k in product(range(5), range(7), range(1, 6), range(6), range(8)):

        def prefers(total, k=k, v=v, c=c):
            return min(1, Q(k, total)) * v >= c

        feasible = [
            n
            for n in range(m + 1)
            if (not n or prefers(h + n)) and (n == m or not prefers(h + n + 1))
        ]
        assert feasible == [counts(h, m, c, v, k)]
        cases += 1
    assert cases == 8400


def test_admissions():
    for h, n, k in product(range(5), range(5), range(10)):
        pool = [Q(4, 5)] * h + [Q(1, 10)] * n
        draws = list(combinations(pool, min(h + n, k)))
        assert finished(h, n, k) == Q(sum(map(sum, draws)), len(draws))


def test_score_allocations():
    for a, b in product(range(6), repeat=2):
        for m in range(a + b + 1):
            feasible = [x for x in range(a + 1) if 0 <= m - x <= b]
            assert capped_range([1, 2, 3, a], [4, 5, 6, b], m) == (min(feasible), max(feasible))
    with pytest.raises(ValueError):
        capped_range([1, 2, 1, 4], [1, 2, 1, 3], 8)


def test_input_definitions():
    d = json.loads(INPUTS.read_text())
    check_scores(d)
    assert d["full"] == [40, 97, 130] and d["energy"] == [4, 38, 39]
    assert sum(d["history"]["all_rows"].values()) == 2278
    c = d["history"]["clusters"]
    assert sum(c[k] for k in ("ACTIVE", "COMPLETED", "WITHDRAWN")) == 335
    assert sum(v for k, v in c.items() if k.endswith("_both")) == 137
    # The energy-only pass chart has no 10-15 bar.
    d["figures"]["energy"]["passed_low_bins"] = 3
    with pytest.raises(ValueError):
        check_scores(d)


def test_recovery():
    def outcome(k):
        return finished(100, counts(100, 10000, 101, 1000, k), k)

    assert all(outcome(k) < 80 for k in range(730))
    assert outcome(730) >= 80
    assert capacity(Q(8638, 10000)) == 729 and capacity(Q(8639, 10000)) == 730
    assert capacity(1) == 100000
    assert priority(100, 10000, 101, 1000, 200) == (990, 90)
    assert counts(100, 10000, 101, 125, 200) == 147
    assert finished(100, 1880, 200, new=Q(89, 235)) == 80
    assert finished(100, 1880, 200, new=Q(4, 5)) == 160


def test_invalid():
    with pytest.raises(ValueError):
        counts(0, 0, 0, 1, 1)
    with pytest.raises(ValueError):
        capacity(Q(101, 100))
    with pytest.raises(ValueError):
        finished(1, 2, 3, new=Q(-1, 100))
