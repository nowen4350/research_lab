"""Check the identified sets against direct scoring and the paper's rounded cells."""

from fractions import Fraction as F
from itertools import product

import pytest
import tariff_choice as game

D = game.read(game.HERE / "tariff-results.json")


def test_full_payoffs_and_feasibility():
    assert D["full"] == {"alone": [-3, -9], "both": [-4, -8], "nash": [8, -138]}
    game.check(D)
    for row in D.values():
        x, y = row["both"]
        a, b = row["nash"]
        # Check all 112 rounding corners independently of the Lean guard formulas.
        for dx, dy, da, db in product((-F(1, 2), F(1, 2)), repeat=4):
            assert x + dx < (a + da) / 10
            assert y + dy > (b + db) / 10
            assert game.weights((x + dx, y + dy), [game.BASE, (a + da, b + db)]) is None


def test_inverse_against_direct_scores():
    pairs = list(product(range(-1, 2), repeat=2))
    for chosen, a, b in product(pairs, repeat=3):
        bounds = game.weights(chosen, [a, b])
        for w in (F(0), F(1, 3), F(1, 2), F(1), F(2), F(3)):
            in_set = bounds is not None and bounds[0] <= w and (bounds[1] is None or w <= bounds[1])
            direct = chosen[0] - w * chosen[1] >= max(a[0] - w * a[1], b[0] - w * b[1])
            assert in_set == direct


def test_observing_retaliation_cannot_recover_intent():
    row = D["full"]
    for a, s in product(range(11), repeat=2):
        q = F(a * s, 100)
        case = game.reply(row, F(a, 10), F(s, 10))
        assert case == game.reply(row, q, 1) == (-3 - q, -9 + q)
        assert game.weights(case, [game.BASE]) == ((3 + q) / (9 - q), None)
        assert game.weights(case, [game.BASE, row["nash"]]) is None


def test_changing_the_reply_reopens_one_case():
    # Remove bilateral imbalances but keep aggregate ones. No other rows substituted.
    row = D["aggregate-only"]
    menu = [game.BASE, row["nash"]]
    assert game.weights(game.reply(row, 0, 1), menu) == (F(2, 3), F(49, 64))
    edge = F(38, 721)
    lo, hi = game.weights(game.reply(row, 1, edge), menu)
    assert lo == hi
    assert game.weights(game.reply(row, 1, edge + F(1, 10000)), menu) is None
    assert [k for k, r in D.items() if game.weights(r["alone"], [game.BASE, r["nash"]])] == [
        "aggregate-only"
    ]


def test_bad_inputs():
    with pytest.raises(ValueError, match="No comparison"):
        game.weights((0, 0), [])
    with pytest.raises(ValueError, match="Probabilities"):
        game.reply(D["full"], 1, -1)
    with pytest.raises(ValueError, match="Incomplete"):
        game.check({})


def test_contingent_response_and_incentive_cost():
    row = D["full"]
    assert game.sequential(row, F(2, 5), F(3, 7)) == (True, True)
    assert game.sequential(row, F(2, 5), 1) == (False, True)
    assert game.sequential(row, F(2, 5), 1, cost=1) == (True, False)
    assert game.sequential(row, 0, 0) == (False, False)
    with pytest.raises(ValueError, match="Negative"):
        game.sequential(row, 1, 1, cost=-1)


def test_rounding_ends_the_strict_separation():
    def thresholds(pair):
        x, y = pair
        half = F(1, 2)
        return [
            game.weights((x + dx, y + dy), [game.BASE])[0]
            for dx, dy in product((-half, half), repeat=2)
        ]

    assert max(thresholds(D["full"]["alone"])) == min(thresholds(D["full"]["both"])) == F(7, 17)
