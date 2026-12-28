"""Check beliefs, optimal fee deviations and both scale choices independently."""

from fractions import Fraction as F
from itertools import product

import pytest
from scale_signal import buyers, mixed


def check_seller(types, belief, quote):
    def revenue(fee):
        r, c = types
        return fee * (belief * (fee <= r.willingness) + (1 - belief) * (fee <= c.willingness))

    # Higher prices with the same sales dominate lower ones.
    candidates = {F(0), *(t.willingness for t in types)}
    assert revenue(quote) == max(map(revenue, candidates))


def test_every_information_set():
    count = 0
    for ticks, prior, cost in product((1, 2, 4, 16), (F(1, 4), F(1, 2), F(3, 4)), range(19, 26)):
        e = mixed(cost, prior, ticks)
        r, c = small = buyers(2, ticks)
        u, v = large = buyers(3, ticks)
        assert 0 < e.expand_if_rotating < 1 and 0 < e.cheap_if_small < 1
        # Reconstruct both posteriors from actual equilibrium play.
        p = prior * (1 - e.expand_if_rotating) / (1 - e.expand_overall)
        q = prior * e.expand_if_rotating / e.expand_overall
        assert p == e.rotate_given_small and q == 1
        for fee in (c.willingness, r.willingness):
            check_seller(small, p, fee)
        check_seller(large, q, u.willingness)

        def stay(buyer, t=e.cheap_if_small, low=c.willingness, high=r.willingness):
            return t * buyer.best(low) + (1 - t) * buyer.best(high)

        assert stay(r) == u.best(u.willingness) - cost
        assert stay(c) > v.best(u.willingness) - cost
        # A pure rotating decision fails either way with this prior.
        assert r.best(r.willingness) < stay(r) < r.best(c.willingness)
        assert prior * r.willingness > c.willingness
        count += 1
    assert count == 84


def test_cost_changes_the_seller_mix():
    low, high = mixed(20), mixed(24)
    assert low.expand_if_rotating == high.expand_if_rotating == F(39, 55)
    assert low.expand_overall == high.expand_overall == F(39, 110)
    assert low.cheap_if_small == F(693, 880)
    assert high.cheap_if_small == F(181, 880)
    assert low.rotate_given_small == F(16, 71)
    assert mixed(22, ticks=2).expand_if_rotating != low.expand_if_rotating


def test_do_not_export_a_formula_to_a_different_game():
    e = mixed(22)
    for cost, prior in [
        (e.lower, F(1, 2)),
        (e.upper, F(1, 2)),
        (22, e.rotate_given_small),
        (22, 1),
    ]:
        with pytest.raises(ValueError):
            mixed(cost, prior)
    with pytest.raises(TypeError):
        mixed(22, 0.5)
