"""Independent price and action enumeration, including the unsecured promise."""

from dataclasses import replace
from fractions import Fraction as Q
from itertools import product

import pytest
import shifting as a


def test_thresholds_over_shared_productivity():
    for i in range(100, 401):
        z = Q(i, 100)
        m = a.common(z)
        assert (a.choose(m).outcome.name == "contest") == (Q(27, 17) < z < Q(7, 2))
        assert (a.choose(m, "seller").outcome.name == "contest") == (Q(13, 9) < z < Q(7, 2))
        assert a.choose(m, "buyer").units == a.choose(m).units


def test_possible_orders_and_chosen_orders():
    p = a.experiments()
    assert a.intervals(p["quiet"]) == [[0, 15]]
    assert a.intervals(p["file"]) == [[0, 15], [34, 36]]
    assert a.intervals(p["gap"]) == [[0, 14]]
    assert a.intervals(p["bond"]) == [[0, 14], [33, 33]]
    for n in ("bond", "shortConditional", "sameAmount", "shortAllOrders"):
        assert a.choose(p[n], "seller").units == 14
    for n in ("conditional", "allOrders"):
        assert a.choose(p[n], "seller").units == 33
    assert a.choose(p["halfBond"]).units == 14
    assert a.choose(p["gap"]).outcome.holder == -3
    assert a.choose(p["cheapFallback"]).outcome.holder == 0
    assert a.intervals(p["quiet"]) == a.intervals(p["noCredit"])


def test_price_grid_against_individual_constraints():
    # Exact multiplication by 20 keeps both endpoints on the integer grid.
    trials = 0
    for speed, credit in product((1, 2, 4), (0, 3, 20, 55)):
        m = replace(a.common(speed), pledge=Q(credit, 20))
        opts = {name: [] for name in ("seller", "joint", "buyer")}

        def future(q, s=speed):
            if s * (12 + q) >= 42:
                return 1800, 1800
            if 9 * s <= 13:
                return 0, 0
            return 180, 180 - 260 // s

        loss, value = future(0)
        for q in range(121):
            if 2 * q * speed > 108 or 108 + q * speed > 120 * speed:
                continue
            fl, fv = future(q)
            feasible = []
            for price in range(40 * q + (credit if q else 0) + 1):
                u = 9 * q + price + loss - fl
                v = 107 * q - price + fv - value
                if u >= 0 and v >= 0:
                    feasible.append(price)
                    opts["seller"].append((u, q))
                    opts["joint"].append((u + v, q))
                    opts["buyer"].append((v, q))
                trials += 1
            d = a.agreement(m, q)
            assert bool(feasible) == d.feasible
            if feasible:
                assert (min(feasible), max(feasible)) == (d.lower * 20, d.upper * 20)
        for role, offers in opts.items():
            assert a.choose(m, role).units == max(offers)[1]
    assert trials > 90000


def test_incentives_after_refusal():
    # Verify the holder's comparison and the buyer's best response.
    n = 0
    for chance, cost, defense, price in product(
        range(11), range(0, 101, 5), range(11), (None, 10, 18, 90)
    ):
        m = replace(a.common(1), chance=Q(chance, 10), filing=cost, defense=defense, backup=price)
        d = a.continuation(m, 0)
        resist = chance + defense <= 10
        contest = (9 * chance if resist else 90) - cost
        backup = 90 - price if price is not None else -1
        assert d.value == max(0, backup, contest)
        if contest > max(0, backup):
            assert d.holder == -min(chance + defense, 10)
            assert d.name == ("contest" if resist else "yield")
        else:
            assert d.name in {"wait", "buy"}
        n += 1
    assert n == 10164


def test_invalid_terms():
    with pytest.raises(ValueError):
        a.agreement(a.common(1), 13)
    with pytest.raises(ValueError):
        replace(a.common(2), backup=7)
    with pytest.raises(ValueError):
        replace(a.common(2), efficiency=2)
    with pytest.raises(ValueError):
        a.choose(a.common(1), "third")
