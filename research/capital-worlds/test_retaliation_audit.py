import itertools
import math
from collections import Counter

import pytest
from retaliation_audit import thousand
from retaliation_blocks import counts, unrank, without
from retaliation_contest import difference, log_cost
from retaliation_exact import choice_sets, possibilities
from retaliation_mirror import event
from retaliation_mirror_plan import HK, roster
from retaliation_predict import continuation
from retaliation_shortfall import account
from trade_signal_data import CN


def test_budget_search_handles_holes_and_nonzero_mixed_allocations():
    import random

    rng = random.Random(184)
    for _ in range(150):
        sizes = [rng.randrange(1, 5) for i in range(6)]
        bills = [rng.randrange(1, 251) for i in range(6)]
        lo, hi = sorted([rng.randrange(1, 601), rng.randrange(1, 601)])
        k = rng.randint(0, sum(sizes))
        complete = set()
        for mask in range(64):
            subset = tuple(i for i in range(6) if mask & (1 << i))
            value = sum(bills[i] for i in subset)
            if sum(sizes[i] for i in subset) == k and lo <= value <= hi:
                complete.add((value, subset))
        assert set(possibilities(sizes, bills, k, lo, hi)) == complete
    rows = [
        {"hs": str(i), "chapter": ch, "family": f, "usd": v, "chosen": y}
        for i, (ch, f, v, y) in enumerate(
            [
                ("10", "a", 100, True),
                ("10", "a", 100, False),
                ("10", "b", 10, True),
                ("10", "c", 14, False),
                ("10", "d", 21, False),
                ("11", "x", 10, True),
                ("11", "y", 5, False),
            ]
        )
    ]
    total, obs, alts = choice_sets(rows)
    assert (total, obs) == (6, ("0", "2", "5"))
    assert sorted(alts) == [("0", "2", "6"), ("0", "3", "5"), ("0", "3", "6"), ("0", "4", "6")]


def test_block_draws_are_uniform_over_feasible_subsets():
    sizes_cases = 0
    for sizes in itertools.product((1, 2, 3), repeat=4):
        subsets = [tuple(i for i in range(4) if mask & (1 << i)) for mask in range(16)]
        for k in range(sum(sizes) + 1):
            valid = {subset for subset in subsets if sum(sizes[i] for i in subset) == k}
            dp = counts(sizes, k)
            ways = dp[0][-1]
            assert len(valid) == ways
            assert valid == {tuple(unrank(dp, sizes, ticket)) for ticket in range(ways)}
            for i, size in enumerate(sizes):
                assert without(dp[0], size) == sum(i not in s for s in valid)
            with pytest.raises(ValueError):
                unrank(dp, sizes, ways)
            sizes_cases += 1
    assert sizes_cases == 729


def test_shortfalls_weight_within_code_and_bound_unknowns():
    import random

    rng = random.Random(460)

    def unit(d, g):
        return dict(
            loss=d >= 0.3,
            full=d >= 0.3 and g >= d,
            fall=d,
            fill=min(g, d),
            outside_not_up=g == 0,
            partial=min(1, g / d) if d else None,
        )

    weights = {"x": 9, "y": 1, "z": 2}
    set1 = {"x": unit(0.5, 0.1), "y": unit(1, 1), "z": None}
    got = account(set1, weights)
    assert got["unweighted_fill"] == 0.6
    assert got["filled_share"] == pytest.approx(1.9 / 5.5)
    lo, hi = got["extremes"]
    for _ in range(500):
        d = rng.choice([0, 0.3, 0.7, 1])
        simulated = {**set1, "z": unit(d, rng.random())}
        assert lo <= account(simulated, weights)["filled_share"] <= hi
    with pytest.raises(ValueError):
        account({}, {})


def test_rounding_bound_and_units():
    stats = Counter()
    assert thousand(b"18.423000000000002", stats, "kg") == 18423
    assert stats["kg"] == 1
    assert thousand(b"18.000", stats, "kg") == 18000
    with pytest.raises(ValueError):
        thousand(b"18.0001", stats, "kg")


def test_subset_probability_normalization():
    pytest.importorskip("numpy")
    score = [1, 0, -2, 0.5, 1, 0.75]
    n = 0
    for count in range(7):
        decisions = list(itertools.combinations(range(6), count))
        total = sum(math.exp(sum(score[i] for i in ids)) for ids in decisions)
        for ids in decisions:
            expected = math.log(total) - sum(score[i] for i in ids)
            mask = [i in ids for i in range(6)]
            assert log_cost(score, mask) == pytest.approx(expected)
            assert log_cost([x + 5000 for x in score], mask) == pytest.approx(expected)
            n += 1
    assert n == 64
    with pytest.raises(ValueError):
        log_cost([], [])


def test_exchange_reprices_the_entire_basket():
    a = {"v": 0.6, "net": 0.1, "scores": {"control": 1}}
    b = {"v": 0.2, "net": -0.4, "scores": {"control": 0.5}}
    assert difference(a, b, 0.6, 0.1, 1) == pytest.approx(
        0.5 + continuation(0.6, 0.1) - continuation(0.2, -0.4)
    )
    assert difference(a, b, 1, 0.2, 2) == pytest.approx(
        0.5 + 2 * (continuation(0.5, 0.1) - continuation(0.3, -0.15))
    )


def test_mirror_distinguishes_global_contraction_and_new_destination():
    with pytest.raises(ValueError):
        roster({"cn": []})
    code = "239900"
    data = {}
    for y in (2024, 2025):
        for i in (0, CN, HK):
            q = {0: 10000, CN: 2000, HK: 100}[i] if y == 2024 else {0: 9500, CN: 1000, HK: 1500}[i]
            data[y * 100 + 1, code, i] = {
                "netWgt": q,
                "primaryValue": 25000,
                "isNetWgtEstimated": True,
            }
    assert event(data, code, "jan", "main")["isolated"]
    assert not event(data, code, "jan", "plus_hk")["loss"]
    assert not event(data, code, "jan", "dollars")["loss"]
    assert event(data, code, "jan", "unestimated") == "missing_weight"
    data[202501, code, 0]["netWgt"] = 5000
    assert not event(data, code, "jan", "main")["isolated"]
    del data[202501, code, CN]
    assert (
        event(data, code, "jan", "main") == "missing_route"
        and event(data, code, "jan", "zero")["loss"]
    )
    del data[202401, code, CN]
    assert event(data, code, "jan", "zero") == "missing_route"
