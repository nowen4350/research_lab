"""Exact timing and acceptance stress tests on the published cooling game."""

import json
from fractions import Fraction as F
from math import sumprod
from pathlib import Path

from reserve_game import BLOCK, award, saddle

GAME = json.loads(Path(__file__).with_name("reserve_game.json").read_bytes())


def responsive(menu, seen):
    # Independent disclosure. On revelation a different delay can follow each order.
    return [[(1 - seen) * cost + seen * max(row) for cost in row] for row in menu["regret"]]


def test_reveal_breakpoint():
    whole = GAME["whole"]
    rows = whole["regret"]
    assert whole["quantities"] == [0, 25000, 50000, 75000, 100000]
    assert rows[2:4] == [[6276, 0, 0], [0, 56062, 62500]]
    assert all(all(x >= y for x, y in zip(rows[i], rows[2], strict=True)) for i in (0, 1, 4))

    mix = list(map(F, whole["buyer"]))
    fixed = [0, 0, 1, 0, 0]
    value = F(whole["value"])
    assert sumprod(mix, map(max, rows)) == 2 * value == F(98062500, 8597)
    cutoff = F(6276, 62500)
    # On each interval the dual uses the hidden delay distribution below.
    for p in (F(0), F(1, 20), cutoff, F(1, 2), F(1)):
        game = responsive(whole, p)
        if p <= cutoff:
            v = value * (1 + p)
            t = (v / 6276 - p) / (1 - p)
            assert saddle(game, mix, [t, 0, 1 - t]) == v
        if p >= cutoff:
            assert saddle(game, fixed, [1, 0, 0]) == 6276
        partial = GAME["partial"]
        assert (
            saddle(responsive(partial, p), list(map(F, partial["buyer"])), [F(5, 6), 0, F(1, 6)])
            == 5230
        )


def test_paid_increment():
    menu = GAME["partial"]
    bids = [(p, BLOCK) for p in menu["asks_twice_cost"]]
    baseline, extended = (menu["regret"][menu["quantities"].index(k)] for k in (50000, 52092))
    extra = F(award(bids, 52092) - award(bids, 50000), 2)
    failed = [c + extra for c in baseline]
    # These three columns are the coefficients in Studies.AwardSelection.worst.
    assert baseline == [6276, 0, 0]
    assert extended == [5230, 3138, 5230]
    assert failed == [11506, 5230, 5230]
    for signed in range(1, 101):
        for lost in range(signed + 1):
            regret = max(
                (signed - lost) * g + lost * b for g, b in zip(extended, failed, strict=True)
            )
            assert regret == 5230 * signed + 6276 * lost
            assert (regret < max(baseline) * signed) == (6 * lost < signed)


def test_identical_marginals():
    # All tables with 100 eligible, 10 potential failures and 50 signers.
    tables = [(x, 10 - x, 50 - x, 40 + x) for x in range(11)]
    assert all(sum(t) == 100 and min(t) >= 0 for t in tables)
    signed_costs = [F(5230 * 50 + 6276 * t[0], 50) for t in tables]
    assert signed_costs[5] == F(58576, 10) < 6276 < signed_costs[10] == F(64852, 10)
