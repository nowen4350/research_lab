"""Check the game against literal trees and the stock inequality against cohorts."""

from fractions import Fraction as F
from itertools import product

import pytest
from robot_game import Rules, Value, solve, vendor
from robot_outlook import CASES, RESULT, audit, check_bridge, pair

from data.evidence import read


def full_tree(rules, left, last, total, visits):
    """Repeat the entire continuation after every move. Never merge histories or bids."""
    if not left:
        visits[0] += 1
        hit = int(total >= 100)
        return (rules.bonus * hit, 0, total, hit)

    def after(delivers, price, other):
        count = max(0, min(last * 2, 11) - int(not delivers))
        b, s, u, h = full_tree(rules, left - 1, count, total + count, visits)
        return (
            b + count * rules.value - (price if delivers else 0),
            rules.renewal * s + (price if delivers else other),
            u,
            h,
        )

    def respond(tick, other):
        p = F(tick, rules.ticks)
        no = after(False, p, other)
        if tick < 0:
            return no
        yes = after(True, p, other)
        return yes if (yes[1] > no[1] or (yes[1] == no[1] and rules.accept_equal)) else no

    def avg(rows):
        return tuple(F(sum(items), len(rows)) for items in zip(*rows, strict=True))

    def best(types):
        menu = range(-1, rules.cap * rules.ticks + 1)
        offers = [avg([respond(t, o) for o in types]) for t in menu]
        return max(offers[::-1] if rules.prefer_trade else offers, key=lambda v: v[0])

    if rules.disclosed:
        return avg([best([o]) for o in rules.outside])
    return best(rules.outside)


def test_independent_uncompressed_trees():
    visits = [0]
    for show, renew, accept, higher in product(
        (False, True), (0, F(1, 2), 1), (True, False), (False, True)
    ):
        rules = Rules(show, renew, accept_equal=accept, prefer_trade=higher)
        got, _ = solve(rules, 5, 2, 80)
        assert got == full_tree(rules, 2, 5, 80, visits)
    assert visits == [24 * 26**2]
    rules = Rules(False, F(3, 4))
    assert solve(rules, 3, 3, 74)[0] == full_tree(rules, 3, 3, 74, visits)
    assert visits[0] == 24 * 26**2 + 26**3


def test_hidden_buyer_cannot_read_the_draw():
    for show in [False, True]:
        root, policy = solve(Rules(show, 1), 10, 1, 70)
        seen = policy[1, 10, 70]
        if show:
            assert [b.price for b in seen] == [1, None]
        else:
            assert len(seen) == 1 and seen[0].takes == (True, False)
        assert root == Value(F(31), F(5, 2), F(161, 2), F(0))


def test_replay_all_1024_draws_against_policy():
    for renewal, show in product((0, 1), (True, False)):
        rules = Rules(show, renewal)
        root, policy = solve(rules, 2)
        assert len(policy) == 129
        totals = [0, 0, 0]
        for draws in product((0, 1), repeat=10):
            rate, stock, paid = 2, 0, 0
            for left, draw in zip(range(10, 0, -1), draws, strict=True):
                bids = policy[left, rate, stock]
                bid = bids[draw if show else 0]
                deal = bid.takes[0 if show else draw]
                rate = min(11, rate * 2) - int(not deal)
                stock += rate
                if deal:
                    paid += bid.price
            totals[0] += stock * rules.value + (stock >= 100) * rules.bonus - paid
            totals[1] += stock
            totals[2] += int(stock >= 100)
        assert totals == [1024 * x for x in (root.buyer, root.fleet, root.hit)]


def test_current_concession_buys_future_orders():
    gain, private, public, policy = pair(2, 1)
    b = policy[10, 2, 0][0]
    assert b.price == 3 and b.takes == (True, True)
    assert policy[9, 4, 4][0].outcome.supplier - policy[9, 3, 3][0].outcome.supplier == F(3, 2)
    assert gain == 2 and private.hit == public.hit == 1
    gain, private, public, _ = pair(2, 0)
    assert (gain, private.hit, public.hit) == (F(71, 8), F(1, 32), 1)
    assert private.fleet == F(1529, 16)


def test_seller_and_unobserved_buyer_type():
    for a, b, w in product(range(6), range(6), (F(0), F(1, 4), F(1, 2), F(1))):
        price, revenue = vendor(a, b, w)
        assert (revenue, -price) == max(
            (fee * (w * (a >= fee) + (1 - w) * (b >= fee)), -fee) for fee in range(7)
        )
    assert vendor(F(71, 8), 2) == (F(71, 8), F(71, 16))
    with pytest.raises(ValueError):
        vendor(1, 2, F(2))
    with pytest.raises(ValueError):
        Rules(True, 0.5)


def test_vary_resolution_and_bonus():
    s = read(RESULT)["sensitivity"]
    assert s["above"] < 2.75 < s["below"]
    assert s["at_fee_4"] == 4 < s["settings"] == 16
    assert s["no_bonus_hit"] == [1 / 512, 1 / 512]
    assert pair(3, 1)[0] > 4 > pair(3, 1, ticks=2)[0]


def test_a_real_stationary_age_profile_accuses_no_one():
    flows = [2000 * 2**i for i in range(13)]
    for mask in range(1, 64, 2):
        stock = [
            sum(flows[i - age] for age in range(min(6, i + 1)) if mask >> age & 1)
            for i in range(13)
        ]
        assert audit(flows, stock)["deficit"] <= 0
    stock = [sum(flows[max(0, i - 4) : i + 1]) for i in range(13)]
    assert audit(flows, stock)["fixed_life_gap"] == 0
    with pytest.raises(ValueError):
        audit(flows[1:], stock)


def test_frozen_application_and_changed_lean_input():
    rows = read(RESULT)["goldman"]["paths"]
    assert tuple(rows) == CASES
    check_bridge(rows)
    assert rows["base"]["fixed_life_gap"] == 920000
    assert sum(v["lag_exact"] for v in rows.values()) == 23
    assert all(v["lag_max_abs"] <= 1000 and v["deficit"] > 0 for v in rows.values())
    rows["base"]["next_max"] += 1
    with pytest.raises(ValueError, match="Lean"):
        check_bridge(rows)
