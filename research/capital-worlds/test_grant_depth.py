"""Independent binary tables, decision trees and count partitions."""

import json
from functools import cache
from itertools import combinations_with_replacement, product

import pytest
from grant_depth import RESULTS, bands, single, validate, width, witness


def spread(values, groups):
    """All possible count transcripts including no answer for class zero."""
    ranges = {}
    for bits in product((0, 1), repeat=len(values)):
        counts = tuple(
            sum(x for x, g in zip(bits, groups, strict=True) if g == k)
            for k in sorted(set(groups) - {0})
        )
        score = sum(x * c for x, c in zip(bits, values, strict=True))
        lo, hi = ranges.get(counts, (score, score))
        ranges[counts] = min(lo, score), max(hi, score)
    return max(hi - lo for lo, hi in ranges.values())


def test_all_count_designs():
    # The solver only looks at intervals. This oracle permits interleaving.
    cases = 0
    for v in combinations_with_replacement((-3, -1, 0, 2), 4):
        assert width(v) == spread(v, (1,) * 4)
        targets = bands(v, 3)
        for k, want in enumerate(targets):
            assert want == min(spread(v, g) for g in product(range(k + 1), repeat=4))
            cases += (k + 1) ** 4
    assert cases == 12390


def test_nonresponse():
    # A refusal is chosen after seeing two groups. Every remaining answer
    # count must be possible for some fixed binary assignment.
    cases = 0
    for v in combinations_with_replacement((-4, -2, -1, 1, 2, 4), 5):
        if min(v) > 0 or max(v) < 0:
            continue
        a = single([x for x in v if x > 0])
        b = single([-x for x in v if x < 0])
        least = min(a["gain"], b["gain"])
        if 2 * least < max(a["mass"], b["mass"]):
            continue

        def guarantee(g, v=v):
            return max(
                sum(abs(x) for x, k in zip(v, g, strict=True) if k != i)
                + width([x for x, k in zip(v, g, strict=True) if k == i])
                for i in (1, 2)
            )

        assert min(map(guarantee, product(range(3), repeat=5))) == sum(map(abs, v)) - least
        cases += 1
    assert cases >= 25


@cache
def depth(w, low):
    if low > 0 or low + sum(w) <= 0:
        return 0
    return 1 + min(
        max(depth(w[:i] + w[i + 1 :], low + x) for x in (0, weight)) for i, weight in enumerate(w)
    )


def test_tree_against_pivot():
    cases = 0
    for w in combinations_with_replacement((1, 2, 3), 5):
        for low in range(-sum(w), 1):
            pivotal = any(
                low + sum(group) <= 0 < low + sum(group) + w[0]
                for group in product(*[(0, b) for b in w[1:]])
            )
            assert (depth(w, low) == len(w)) == pivotal
            if pivotal:
                chosen = witness(w, low)
                assert low + sum(chosen) <= 0 < low + sum(chosen) + min(w)
            cases += 1
    assert cases == 231


def test_extra_margins_and_fixed_decisions():
    v = (-9, -5, 4, 6)
    assert spread(v, (1, 1, 2, 2)) == 6
    assert spread((*v, 0, 0, 0, 0), (1, 1, 2, 2, 1, 1, 2, 2)) == 24
    assert bands(v, 0) == [24]
    assert bands(v, 4)[-1] == 0
    with pytest.raises(ValueError, match="witness"):
        witness([2, 12], -5)
    with pytest.raises(ValueError, match="budget"):
        bands([1], 2)


def test_release():
    tables = json.loads(RESULTS.read_text())
    assert set(tables) == {"1", "2"}
    for t in tables.values():
        validate(t)
        for corrupt in (
            {"least_weight": 0},
            {"witness_sum": -t["minimum_score"] + 1},
            {"remaining_two_broad": 0},
        ):
            with pytest.raises(ValueError):
                validate(t | corrupt)
    assert sum(t["first"] for t in tables.values()) == 3604
    assert [t["unread"] for t in tables.values()] == [84, 17]
