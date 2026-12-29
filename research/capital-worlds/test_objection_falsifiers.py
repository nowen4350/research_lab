"""Check the new certificates by finite enumeration and perturb their premises."""

from collections import Counter
from datetime import date
from itertools import combinations, product
from random import Random
from types import SimpleNamespace

import pytest
from objection_customs import Trade, cap, neighborhood, origin_optimum
from objection_overlap import drift, retention
from objection_tubes import LORAIN_T, pairs, plant


def req(doc, t, origin="A", code="7207120010"):
    return SimpleNamespace(
        doc=doc, tonnes=t, origins=(origin,), code=code, buyer="b", day=date(2020, 5, 5)
    )


def test_selective_link_loss_sharp():
    data = [
        (req(k, weight), i)
        for i, (k, weight) in enumerate([(1, 20), (1, 20), (1, 20), (2, 60), (2, 60), (3, 12)])
    ]
    out = retention(data, 192, 165)
    best = {}
    for n in range(len(data) + 1):
        bounds = []
        for subset in combinations(data, len(data) - n):
            mass = sum(r.tonnes for r, i in subset)
            distinct = sum({r.doc: r.tonnes for r, i in subset}.values())
            bounds.append(192 - mass + distinct)
        best[n] = max(bounds)
    assert best[0] == out["upper_by_lost_links_t"]["0"]
    assert best[5] == out["upper_by_lost_links_t"]["5"]
    assert out["links_to_lose_before_possible"] == min(k for k, v in best.items() if v >= 165)
    assert drift(data, 192, 160, 165)["unsupported_needed_t"] == 41
    with pytest.raises(ValueError):
        drift([], 1, 1)


def test_origin_pool_against_compatible_assignment():
    rng = Random(51)
    for _ in range(60):
        caps = {t: rng.randrange(5) for t in "ABC"}
        classes = {t: rng.randrange(1, 3) for t in [("A",), ("A", "B"), ("B", "C"), ("*",)]}
        # One unit from any group can take one slot or stay out of the assignment.
        options = [
            ((*"ABC", None) if t == ("*",) else (*t, None))
            for t, n in classes.items()
            for _ in range(n)
        ]
        exact = max(
            len(p) - p.count(None)
            for p in product(*options)
            if all(p.count(k) <= n for k, n in caps.items())
        )
        assert origin_optimum(classes, caps) == exact
    assert origin_optimum({("A",): 1}, {"B": 2}) == 0


def test_unobserved_codes_pass_in_full():
    key = "7207120010"
    t = Trade(
        {key: "identical"},
        {key: (5000, 6000)},
        {"A", "B"},
        {key: ({"A": 2000, "B": 3000}, {"A": 4000, "B": 2000})},
        2,
    )

    t.by_code[key] = tuple(Counter(d) for d in t.by_code[key])
    z = cap([req(1, 10), req(2, 5, code="unknown")], t, t)
    assert z["unrestricted_code_t"] == 5 and z["max_listed_t"] == [9, 13]
    assert z["max_any_country_t"] == [15, 15]
    assert neighborhood(req(1, 1, "missing"), t.countries) == ("*",)
    assert cap([req(1, 11, "missing")], t, t)["max_listed_t"] == [10, 11]
    assert cap([req(1, 12)], t, Trade({}, t.totals, t.countries, t.by_code, 2))["max_listed_t"] == [
        12,
        12,
    ]


def test_disjoint_matching_range():
    rng = Random(71)
    for _ in range(100):
        a, b = [
            [(req(i, 1), rng.randrange(2)) for i in range(rng.randrange(1, 8))] for _ in range(2)
        ]
        lo, hi = pairs(a, b, lambda r: r.buyer)["difference_count"]
        m = min(len(a), len(b))
        delta = [
            sum(v for r, v in right) - sum(v for r, v in left)
            for left in combinations(a, m)
            for right in combinations(b, m)
        ]
        assert [lo, hi] == [min(delta), max(delta)]
    assert pairs(a, [(req(40, 1), 0)], lambda r: r.doc)["change_range"] is None


def test_seamless_reopening():
    q = SimpleNamespace(r=req(1, LORAIN_T / 4))
    assert plant([q], "never")["common_ratio"] == 0
    assert 3.98 < plant([q], "always")["common_ratio"] <= 4
    assert plant([q], "jan")["common_ratio"] < plant([q], "july")["common_ratio"]
    with pytest.raises(ValueError):
        plant([q], "never", 30)
