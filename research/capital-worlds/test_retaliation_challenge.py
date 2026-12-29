"""Finite counterexamples and exhaustive checks of ranking power."""

import itertools
import random
from collections import Counter

import pytest
from retaliation_challenge import ceiling, inclusion
from retaliation_score import ranks


def unit(i, score, pivot, chosen):
    return {
        "hs": str(i),
        "chapter": "11",
        "family": str(i // 3),
        "chosen": chosen,
        "scores": {"game": score, "linear": pivot},
    }


def bounds(rows):
    fixed = Counter(r["family"] for r in rows if r["chosen"])
    all_values = []
    subset = []
    for ids in itertools.combinations(range(len(rows)), sum(fixed.values())):
        panel = [{**r, "chosen": i in ids} for i, r in enumerate(rows)]
        v = ranks(panel, ("game", "linear"))[0]["macro"]
        gain = v["game"] - v["linear"]
        all_values.append(gain)
        if Counter(panel[i]["family"] for i in ids) == fixed:
            subset.append(gain)
    return all_values, subset


def test_quotas_exact_even_with_ties():
    rng = random.Random(293)
    n = 0
    for size in (4, 6, 8):
        for quota in range(1, size):
            for _ in range(10):
                chosen = set(rng.sample(range(size), quota))
                rows = [
                    unit(i, rng.randrange(5), rng.randrange(5), i in chosen) for i in range(size)
                ]
                a = ceiling(rows)
                both = bounds(rows)
                n += len(both[0])
                for name, values in zip(("chapter", "heading"), both, strict=True):
                    for label, func in (("min", min), ("max", max)):
                        assert a[name + "_" + label] == pytest.approx(func(values), abs=2e-7)
    assert n == 3300


def test_family_inclusion_and_no_information():
    assert inclusion({"a": (2, 4), "b": (1, 3)}, {"a": 2, "b": 1}) == pytest.approx(1 / 18)
    assert inclusion({"a": (1, 4)}, {"a": 2}) == 0
    with pytest.raises(ValueError):
        ceiling([unit(1, 1, 1, True)])
    ties = ceiling([unit(1, 1, 1, True), unit(2, 1, 1, False)])
    assert ties["chapter_max"] == ties["chapter_min"] == 0


def test_draws_respect_groups_and_do_not_reuse():
    np = pytest.importorskip("numpy")
    from retaliation_baskets import describe, draws

    for k in (1, 3):
        rows = [{**unit(i, 0, 0, i < k or i == 4), "family": i // 4} for i in range(5)]
        free, a = draws(rows, np.eye(5), "heading", 800, 97)
        assert np.equal(a[:, 4], 1).all() and free == k
        assert np.logical_or(a == 0, a == 1).all()
        assert np.equal(a.sum(axis=1), k + 1).all()
        assert np.max(np.abs(a.mean(axis=0)[:4] - k / 4)) < 0.07
        assert describe(3, np.array([2, 3, 3, 4])) == [3, 3, 0.5]
        with pytest.raises(ValueError):
            draws(rows, np.eye(4), "chapter", 5, 97)
        with pytest.raises(ValueError):
            draws(rows, np.eye(5), "chapter", 0, 97)
