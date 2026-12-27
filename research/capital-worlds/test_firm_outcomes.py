"""Use toy populations to check suppression, timing, scores and scope."""

from fractions import Fraction as Q
from itertools import product

import firm_outcomes as out
import firm_plan as plan
import firm_scores as scores
import firm_survey as survey
import pooled_firms as pool
import pytest


def test_published():
    x = out.read(out.OUT)
    records = out.read(out.LEDGER)["documents"]
    assert out.finish(x, records) == x
    assert x["first_calls"] == [False, False, True, False, False]
    assert x["later_calls"] == [True, False, True, True]
    assert x["certificates"]["distance"] == [12075855, 141882, 30167199, 21506191]
    assert x["sizes"]["coverage"] == [19, 9]
    assert x["sizes"]["narrow"] == 3
    assert x["transfer"]["drop_sector"] == [14, 14, 0, 14]
    assert x["separate"]["sector31"] == [7460, 12620, 9630]
    x["primary"]["13"]["sums"][2] += 1
    with pytest.raises(ValueError):
        out.finish(x, records)


def test_tags():
    assert [plan.ticks(x) for x in ("*", None, "N", "0.0%", "4.9%", "99.09%", "100.0%")] == [
        None,
        None,
        None,
        0,
        490,
        9909,
        10000,
    ]
    for s in ("1", "13.077%", "122.1%", "-1.0%"):
        with pytest.raises(ValueError):
            plan.ticks(s)


def test_sharp_missing():
    checked = 0
    for u in range(1, 21):
        for a, b, p in product(range(u + 1), range(u + 1), (1, 2)):
            grid = [abs(a - y) ** p - abs(b - y) ** p for y in range(u + 1)]
            assert scores.bounds(a, b, u, p) == (min(grid), max(grid))
            checked += 1
    assert checked == 6620
    for case in ((1, 2, 1, 2), (0, 0, 2, 3), (-1, 1, 1, 1)):
        with pytest.raises(ValueError):
            scores.bounds(*case)


def test_common_unknown():
    a, b = Q(2200, 3), Q(2300, 7)
    forecasts = (Q(0), b, Q(0), a, b, a)
    cases = [("11", "A", 0, 500, forecasts, 1200), ("11", "G", 1, 400, forecasts, None)]
    result = scores.pool_score(cases)
    assert result["delta"][0] == [0, 0]
    for y in [0, 10000]:
        delta = ((b - 1200) ** 2 - (a - 1200) ** 2 + (b - y) ** 2 - (a - y) ** 2) * 50
        lo, hi = result["delta"][1]
        assert lo <= delta <= hi
        assert min(abs(delta - lo), abs(hi - delta)) < 1


def test_prior():
    checked = 0
    for m, x, v, w in product(range(6), range(6), range(5), range(1, 5)):
        a = pool.shrink(m, x, v, w)
        assert min(m, x) <= a <= max(m, x)
        for z in range(7):
            before = v * v * (m - z) ** 2 + w * w * (x - z) ** 2
            after = v * v * (m - a) ** 2 + w * w * (x - a) ** 2
            assert before - after == (v * v + w * w) * (z - a) ** 2
            checked += 1
    assert checked == 5040
    with pytest.raises(ValueError):
        pool.shrink(1, 2, 1, 0)


def test_holdout():
    t = {
        (s, k, q): list(range(28))
        for s in ("11", "21", "22", "23", "31")
        for k in plan.SIZES
        for q in (7, 28)
    }
    initial = list(pool.predict(t, t))
    assert len(initial) == 4 * 4 * 7
    assert {r[2] for r in initial} == {11, 12, 13, 14}
    assert all(i != "31" for i, *_ in initial)
    for (s, _, _), v in t.items():
        v[15:] = [10000] * 13
        if s == "31":
            v[:] = [None] * 28
    assert list(pool.predict(t, t)) == initial
    assert pool.point([1, 2], [1, 2, 3], 4, 5, 1) is None
    assert pool.point([1, 2, 3], [1, 2], 4, 5, 1) is None
    assert pool.point([1, 2, 3, None], [1, 2, 3], 4, 5, 0)[4] == 5


def test_outcome_selection():
    t = {("31", k, q): [0] * 28 for k in plan.SIZES for q in (7, 28)}
    t["31", "G", 28][0] = 50
    t["31", "A", 28][0] = None
    locked = list(plan.forecasts(t, 13))
    t["31", "G", 7][13] = None
    assert list(plan.forecasts(t, 13)) == locked
    assert len(locked) == 76
    r = scores.primary(t, 13)
    assert (r["n"], r["missing"], r["radius"], r["intention_missing"]) == (75, 1, 100, 100)


def test_block_and_tipping():
    cells = {("31", "A", 7): [10, None, 0, 1, 0, 2], ("31", "G", 7): [None, 3, 1, 0, 0, 3]}
    u = scores.endpoint(cells, cells, "31", 0)
    assert u == [4, 3, 4, -10006, 9994, 7]
    old, new = out.read(out.OUT)["sizes"]["manufacturing"]
    assert old[2] * new[1] > new[2] * old[1] and (old[2] - old[1]) * 6 < (new[2] - new[1]) * 5
    for x in range(10001):
        assert (old[3] + x > new[3]) == (x > 3380)


def test_all_matching_marginals():
    counts = {}
    for i, j, k in product(range(32), repeat=3):
        triple = tuple(x.bit_count() for x in (i, j, k))
        counts.setdefault(triple, set()).add((i | j | k).bit_count())
    assert len(counts) == 216
    for triple, v in counts.items():
        lo, hi = survey.interval(triple, 5)
        assert v == set(range(lo, hi + 1))
    for vals in ([], [1, -1], [10001]):
        with pytest.raises(ValueError):
            survey.interval(vals)


def test_denominators():
    d = out.read(out.OUT)
    s = d["supplement"]
    r = survey.shop(s, [3420, 550, 1060])
    assert r["price"] == [6030, 810, 4884300]
    assert r["yes"][-4:] == [340, 790, 490, 470]
    assert r["unclear"][-1] == 2670
    assert r["plan"] == [1740, 2450, 5900, 4263000, 10266000]
    assert r["reports"] == d["certificates"]["reports"]
    assert sum(s[f"11.{i}"][0] for i in range(1, 4)) == 10000
