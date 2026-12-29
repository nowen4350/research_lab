"""The public three-product game and the counterexample to interchangeable filings."""

from datetime import date, timedelta
from itertools import combinations, product
from math import fsum, prod

import pytest
from objection_calls import capacity, choice, game, law, scenarios, shortfall
from objection_flow import Lot, Rate, allocate, compress
from objection_menu import ranks


def test_equivalent_histories_and_different_responses():
    values = scenarios()
    prior = values["no_charge"]
    assert len({p["joint"] for p in prior.values()}) == 1
    assert prior["common"]["menu"] == pytest.approx((0.55, 0, 0, 0.45))
    assert prior["spread"]["expected_uncovered_t"] == 0 < prior["common"]["expected_uncovered_t"]
    after = values["charge"]
    assert after["spread"]["joint"] == prior["spread"]["joint"]
    assert after["common"]["menu"] == pytest.approx((0.37, 0, 0, 0.63))
    assert after["common"]["response_three"] == pytest.approx((0.5, 0.5, 0, 0))
    assert values["half_price"]["common"]["response_three"][3] > 0.16
    assert values["current_spare"]["spread"]["expected_uncovered_t"] > 0


def test_solution_against_continuous_cost_partition():
    for values in ((0, 1, 1.5, 3), (0, 0, 0, 0), (0, -1, 2, 4), (0, 1, 3, -1), (1, 1.5, 1.6)):
        ref = [0] * len(values)
        for i in range(600):
            c = (i + 0.5) / 100
            ref[max(range(len(values)), key=lambda j: values[j] - j * c)] += 1
        assert choice(values, 6) == pytest.approx([x / 600 for x in ref], abs=1 / 600)


def test_expected_deficit_against_all_demand_and_ruling_patterns():
    miss = capacity()
    for q in (0.09, 0.5, 1.0):
        for kind in ("common", "spread", "independent"):
            size = law(q, kind)
            assert fsum(k * p for k, p in enumerate(size)) == pytest.approx(3 * q)
            for common in (False, True):
                predicted = shortfall(size, miss, 0.8, common)
                actual = [0.0] * 4
                for k, weight in enumerate(size):
                    sets = list(combinations(range(3), k))
                    for items in sets:
                        for result in product((0, 1), repeat=3):
                            if common:
                                prob = 0.8 if sum(result) == 3 else 0.2 if not sum(result) else 0
                            else:
                                prob = prod(0.8 if z else 0.2 for z in result)
                            for n in range(4):
                                deficit = miss[sum(result[i] for i in items if i < n)]
                                actual[n] += prob * weight * deficit / len(sets)
                assert predicted == pytest.approx(actual)


def test_metric_and_short_ton_ambiguity_changes_one_decision():
    from objection_supply import NET

    assert 1500 < 1700 * NET < 1500 * 365 / 348 < 1700
    assert capacity()[1] == 0
    assert capacity(NET)[1] == pytest.approx(29.61508990685)
    assert pytest.approx(0.32675220224) == 1700 * NET * 348 / (365 * 4500)


def test_prefix_against_independent_network():
    start = date(2018, 8, 1)
    for usable in (0.35, 1.0):
        rate = [Rate("plant", start, start + timedelta(days=365), 1700 * usable / 365)]
        for lead, days in [(150, [133, 187, 241, 295, 348]), (67, [50, 125, 199, 274, 348])]:
            for k, gap in enumerate(capacity(usable, lead)):
                if k:
                    jobs = [
                        Lot(start, start + timedelta(days=x), ("plant",), 300 * k) for x in days
                    ]
                    out = allocate(compress(jobs, rate), 1)
                    assert 1500 * k - out.served == pytest.approx(gap, abs=1e-6)


def test_guarded_cost_and_scale():
    with pytest.raises(ValueError):
        game(0.2, "common", -1)
    with pytest.raises(ValueError):
        law(-0.1, "spread")
    with pytest.raises(ValueError):
        law(0.1, "invalid")
    with pytest.raises(ValueError):
        choice([], 1)
    with pytest.raises(ValueError):
        capacity(2)
    with pytest.raises(ValueError):
        shortfall((1, 1, 0, 0), capacity(), 0.5)


def test_exact_ordering_with_ties():
    def count(high):
        return ranks((0, (t, t), i in high) for i, t in enumerate([1, 2, 2, 4, 4, 4]))

    cases = [count(k) for k in combinations(range(6), 2)]
    assert all(v["placements"] == 15 and v["smallest_placements"] == 2 for v in cases)
    assert sum(x["all_smallest"] for x in cases) == 2
    assert not count([1, 2])["all_smallest"]
    assert not count([])["all_smallest"]
    with pytest.raises(ValueError):
        ranks([(0, (2, 1), False)])
