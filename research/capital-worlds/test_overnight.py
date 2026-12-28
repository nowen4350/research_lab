"""Independent rational recursion and physical archive checks."""

from dataclasses import replace
from fractions import Fraction as F
from itertools import product

import pytest
from order_game import Contract, Stages, accepted, market, report
from overnight import boards, compare
from overnight_evidence import fit, trials


def plus(*rows):
    return tuple(map(sum, zip(*rows, strict=True)))


def weighted(row, p):
    return tuple(x * p for x in row)


def expand(c, left, learned, wait):
    """Direct game over sets, not bit masks. No merging or compiled expressions."""
    if not left:
        return (F(0),) * 3

    def continuation(new, blocked):
        no_change = expand(c, left - 1, new, blocked)
        reset = expand(c, left - 1, set(), blocked)
        return plus(weighted(no_change, c.persist), weighted(reset, 1 - c.persist))

    def family(i):
        free = max(0, wait - 1)
        if i in learned:
            return plus((100, 0, 0), continuation(learned, free))
        # Trial always reveals the shift. A paid bench may withhold it.
        trial = plus((50, 0, 0), continuation(learned | {i}, free))
        if wait:
            return trial
        renew = continuation(learned | {i} if c.disclose else learned, c.downtime)
        options = []
        for price in c.prices:
            offer = plus((100 * c.success - price, price - c.cost, 1), renew)
            paid = offer[0] > trial[0] or (c.accept_tie and offer[0] == trial[0])
            options.append(offer if paid else trial)
        return max([*options, trial], key=lambda v: v[1])

    return weighted(plus(*(family(i) for i in range(c.families))), F(1, c.families))


def test_compiled_markets_against_unmerged_history():
    n = 0
    for reveal, tie, p in product((False, True), (False, True), (F(0), F(2, 3), F(1))):
        c = Contract(families=2, persist=p, disclose=reveal, accept_tie=tie)
        dag, root, _ = market(c)
        _, _, ledger = dag.run(root, 3, {1, 2, 3})
        for left, (_, values, scale) in ledger.items():
            for (mask, wait), i in dag.index.items():
                learned = {j for j in range(2) if mask & (1 << j)}
                assert expand(c, left, learned, wait) == tuple(F(v, scale) for v in values[i])
                n += 1
    assert n == 288


def test_two_players_and_tie_order():
    d = Stages(["start"])
    a = d.leaf("start", 6, 8)
    b = d.leaf("start", 9, 10)
    tie = d.leaf("start", 9, 2)
    # Both parties prefer b. Treating the seller as minimizing buyer value fails.
    for role in ("seller", "buyer"):
        r = d.branch(a, b, player=role)
        assert d.run({"start": r}, 2)[0] == [(18, 20, 0)]
    r = d.branch(tie, b, player="buyer")
    assert d.run({"start": r}, 1)[0] == [(9, 2, 0)]


def test_mixed_denominators_and_equal_branch_reuse():
    d = Stages([0, 1])
    a = d.leaf(0, 9, 2)
    b = d.leaf(1, 0, 7)
    x = d.branch(a, b, p=F(1, 3))
    y = d.branch(a, b, p=F(1, 5))
    assert x == d.branch(a, b, p=F(1, 3))
    vals, scale, _ = d.run({0: d.branch(y, x, player="buyer"), 1: y}, 1)
    assert F(vals[0][0], scale) == 3
    assert F(vals[1][1], scale) == 6
    with pytest.raises(ValueError):
        d.branch(a, b, p=F(11, 10))
    with pytest.raises(ValueError):
        d.run({0: x}, 2)
    with pytest.raises(ValueError):
        d.leaf(0, 0.1, 0)


def test_lean_renewal_limit():
    # With cost zero the lab will sell for 10 after accounting for the buyer's
    # future knowledge. A second bench can work immediately in the next period.
    c = Contract(families=1, success=F(1), cost=0, downtime=0)
    d, r, o = market(c)
    _, _, policies = d.run(r, 2, {1, 2})
    assert [accepted(o[0, 0], t[0], True) for t in policies.values()] == [50, 10]
    assert report(replace(c, disclose=True), 2)["initial_fee_by_horizon"]["2"] == 50


def test_policy_reaction_and_missing_state():
    c = Contract()
    z = compare(c, 10)
    assert z["shared"]["seller_per_order"] > z["sealed"]["seller_per_order"]
    assert z["shared"]["shipped_share"] > z["sealed"]["shipped_share"]
    if_reset = compare(replace(c, persist=F(0)), 10)
    for field in ("booked_share", "shipped_share", "buyer_per_order", "seller_per_order"):
        assert if_reset["sealed"][field] == if_reset["shared"][field]
    dag, roots, _ = market(c)
    vals, scale, _ = dag.run(roots, 1)
    assert vals[dag.index[0, 1]][0] == 50 * scale
    assert vals[dag.index[7, 1]][0] == 100 * scale
    # Same equipment status, but losing the mask would lose payoff information.
    assert (
        report(replace(c, accept_tie=False, disclose=True), 1)["initial_fee_by_horizon"]["1"] == 30
    )


def test_markov_observation_and_robust_design():
    assert boards("mean")["mean"] == 0
    assert boards("mean", tolerance=F(1))["mean"] == 3
    assert boards("coupon")["mean"] == 2
    assert boards("blind")["mean"] == 1.5
    assert boards("learn")["per_slot"] == [0.5, 1, 1]
    assert boards("learn", persist=F(0))["mean"] == 1.5
    assert boards("learn", persist=F(4, 5))["mean"] == pytest.approx(2.3)
    with pytest.raises(ValueError):
        boards("blind", cycles=0)


def test_attempts_use_recorded_indices():
    assert trials([("a", 4, "pass"), ("b", 0, "fail"), ("a", 1, "fail")]) == {"a": [0, 1], "b": [0]}
    for rows in ([], [("a", 0, None)], [("a", 0, "fail"), ("a", 0, "pass")]):
        with pytest.raises(ValueError):
            trials(rows)


def test_clock_against_subsets():
    for t in product((1, 2, 3), repeat=4):
        for h in range(13):
            truth = max(
                sum(x)
                for x in product((0, 1), repeat=4)
                if sum(a * b for a, b in zip(t, x, strict=True)) <= h
            )
            assert fit(t, h) == truth
