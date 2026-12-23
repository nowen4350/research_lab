"""Numerical checks for the two businesses, workers and contract alternatives."""

from fractions import Fraction as F
from itertools import product

from capital import capacity


def changes(fee, wages):
    """Buyer residual, supplier residual and wage change at unchanged final receipts."""
    return 100 - fee, (fee - wages) - (100 - 60), wages - 60


def test_quantity_and_cash_flows():
    for fee, wages, home in [(100, 60, 0), (100, 30, 15), (80, 30, -5), (40, 30, -45)]:
        assert capacity((1,), (1,), kits=1, budget=110, setup=fee, price=10) == 1
        buyer, vendor, labor = changes(fee, wages)
        assert vendor + F(labor, 2) == home == 0 - buyer - F(labor, 2)
    assert changes(80, 30)[1] == 10


def test_balance_and_loss_across_ownership_shares():
    shares = (F(0), F(1, 2), F(1))
    for b, v, w in product(shares, repeat=3):
        for fee, wages in product([0, 40, 80, 85, 100, 110], [0, 30, 60, 90]):
            buyer, vendor, labor = changes(fee, wages)
            home = b * buyer + v * vendor + w * labor
            foreign = (1 - b) * buyer + (1 - v) * vendor + (1 - w) * labor
            assert home + foreign == 0
            assert (home < 0) == ((v - w) * (60 - wages) < (v - b) * (100 - fee))


def test_best_quote_and_no_maximum_if_equality_is_rejected():
    for ceiling, cost in product(range(8), repeat=2):
        outcomes = [p - cost if p <= ceiling else 0 for p in range(9)]
        assert (outcomes[ceiling] == max(outcomes)) == (cost <= ceiling)
        if cost >= ceiling:
            continue
        for p in range(9):
            better = F(p + ceiling, 2) if p < ceiling else F(cost + ceiling, 2)
            assert better < ceiling and better - cost > (p - cost if p < ceiling else 0)
    # Changing the quote domain changes the conclusion.
    assert max(range(41), key=lambda p: p - 30 if p < 40 else 0) == 39
