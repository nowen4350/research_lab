"""Audit timing, the optimum for the proxy, population, unknowns and the score."""

import math
from collections import Counter
from datetime import datetime
from fractions import Fraction
from itertools import permutations, product

import pytest
from air_imports import carry
from choose import TAPES, rank, schedules, signals, thresholds
from import_case import labels, paired
from power_case import cash, covered
from replay_cases import FORWARD, OUTPUT, check, review_rows, verify

from data.evidence import read


def test_rank_policy_against_all_arrival_orders():
    # Independent of the induction, count how often it catches the maximum.
    for n in range(1, 8):
        for slots in (1, 2, 4):
            hits = 0
            for order in permutations(range(1, n + 1)):
                used = schedules(order, slots)["optimal_rank"]
                assert len(used) <= slots
                hits += (order.index(n) + 1) in used
            assert Fraction(hits, math.factorial(n)) == thresholds(n, slots)[1]


def test_prefix_has_no_lookahead():
    for tail in product((None, 1, 10), repeat=3):
        base = [2, 4, None, 4, 3, 5]
        calls = schedules([*base, *tail])
        reference = schedules([*base, 6, 7, 8])
        for rule in calls:
            assert [i for i in calls[rule] if i <= 6] == [i for i in reference[rule] if i <= 6]
        assert calls["first"][:3] == [1, 2, 6]
        assert calls["wait_five"][0] == 6


def test_interval_end_and_payment():
    days = ["2024-07-01"]
    at = datetime(2024, 7, 1, 15)
    assert not covered(at, days)
    assert covered(at, days, shift=15)
    assert covered(at.replace(hour=18), days)
    assert not covered(at.replace(hour=18, minute=15), days)
    assert not covered(at.replace(day=2, hour=16), days)
    assert cash(4, 8)["net_cents"]["250"] == 100 * (68550 - 24 * 250)
    assert cash(0, 0)["break_even_per_mwh"] is None


def test_mixing_and_zero_origin():
    # China halves, everyone else grows fivefold but is capped at doubling.
    values = signals((0, 0, 100, 90), (0, 0, 95, 45), (0, 0, 1000, 200), (0, 0, 200, 150))
    assert values == {
        "mix": Fraction(17, 10),
        "trend": Fraction(19, 20),
        "exposure": -Fraction(3, 4),
    }
    assert signals((0, 0, 2, 0), (0, 0, 1, 1), (0, 0, 100, 60), (0, 0, 100, 40))["mix"] == Fraction(
        3, 5
    )


def test_population_and_ties():
    good = (b"goods", "NO", 1000, 250)
    tapes = {k: (dict.fromkeys("badce", good), {}) for k in TAPES}
    tapes["2507"][0]["b"] = (*good[:2], 999, 250)
    tapes["2512"][0]["c"] = (*good[:3], 249)
    tapes["2604"][0]["d"] = (b"new", "NO", 1000, 250)
    assert all(keys == ["a", "e"] for keys in rank(tapes)["NO"].values())


def test_missing_and_boundary():
    base = dict.fromkeys("abcd", (b"x", "NO", 1000, 300))
    later = {"a": (b"x", "NO", 800, 0), "b": (b"x", "NO", 801, 0), "c": (b"y", "NO", 0, 0)}
    assert labels(base, base, later, 20) == ({"a"}, {"c", "d"})


def test_sharp_paired_bounds():
    a, b = set("abcd"), set("cdef")
    for values in product((0, 1, 2), repeat=6):
        hit = {k for k, v in zip("abcdef", values, strict=True) if v == 1}
        missing = {k for k, v in zip("abcdef", values, strict=True) if v == 2}
        bounds = paired(a, b, hit, missing)
        outcomes = []
        for completion in product((0, 1), repeat=len(missing)):
            truth = hit | {k for k, v in zip(missing, completion, strict=True) if v}
            outcomes.append(len(a & truth) - len(b & truth))
        assert (min(outcomes), max(outcomes)) == (bounds["low"], bounds["high"])


def test_gross_stock_needs_the_right_variant():
    assert carry(Counter(a=3, b=5), Counter(a=5, c=3)) == (8, 3)


def test_public_totals_and_reject_change():
    verify()
    out, forward = read(OUTPUT), read(FORWARD)
    check(out, forward)
    out["imports"]["NO"]["primary"]["hits"]["mix"] -= 1
    with pytest.raises(ValueError, match="Pair"):
        check(out, forward)


def test_private_list_has_one_row_per_product_and_exact_thresholds():
    keys = [f"{i:010d}" for i in range(20)]
    orders = {"NO": {"trend": keys, "mix": keys[1:] + keys[:1]}}
    rows = dict.fromkeys(keys, (b"=example", "NO", 1001, 250))
    data = {m: (rows, {}) for m in ("2604", "2507", "2607")}
    out = list(review_rows(orders, data))
    assert [r[0] for r in out] == ["Trend", "Both", "Mix"]
    assert out[1][4:8] == [2, 1, 1001, 800]
    assert out[0][1:3] == ["HS 0000000000", "'=example"]
