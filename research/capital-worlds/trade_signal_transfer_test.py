"""Synthetic checks on direction, missing data and mechanical shock comparisons."""

import itertools
import math
import unittest
from fractions import Fraction

from trade_signal_data import US, Market, Route
from trade_signal_fit import SCALE
from trade_signal_transfer import counterflows, mechanical, turnover
from trade_signal_transfer_score import debit


def market(a, b, *, gap=0):
    return Market.build(
        {
            US: Route(100_000, 10_000),
            1: Route(1000, a, 1000, b, gap),
            2: Route(500, 200, 200, 100),
        }
    )


class TransferTest(unittest.TestCase):
    def test_same_supplier_only(self):
        start, finish = market(200, 50), market(100, 130)
        self.assertEqual(counterflows(start, finish), {1: (80, 0), 2: (0, 0)})
        self.assertEqual(counterflows(finish, start)[1], (0, 80))
        self.assertEqual(counterflows(start, market(100, 40))[1], (0, 0))
        self.assertAlmostEqual(turnover(start, finish)["down"], math.log1p(0.01))
        self.assertEqual(turnover(None, finish)["covered"], 0)

    def test_incomplete_away_sales_remove_credit(self):
        start, finish = market(200, 50, gap=1), market(100, 130)
        self.assertEqual(counterflows(start, finish), {2: (0, 0)})
        r = turnover(start, finish)
        self.assertEqual(r["covered"], 2 / 3)
        self.assertGreater(r["down"], 0)
        self.assertEqual(r["up_elsewhere"], 0)
        self.assertEqual(counterflows(market(None, 50), finish), {})
        with self.assertRaises(ValueError):
            turnover(start, market(None, 100))

    def test_all_declines_survive_the_return_screen(self):
        start, base = market(200, 50), market(100, 130)
        after = Market.build({1: Route(1000, 220, 1000, 30), 2: Route(100, 150, 200, 500)})
        # 80 previously went out. Up to 100 may now come back. Another origin loses 50.
        self.assertEqual(debit(start, base, after), (80, 50, 30))
        self.assertEqual(debit(None, base, after), (0, 50, -50))

    def test_hurdle_preserves_historical_pairs(self):
        shocks = [(3, 8, 2, -4), (7, 10, 4, 6), (6, 4, 3, 2), (4, 8, 4, 10)]
        draws = [(a * d, u * g) for u, a, d, g in shocks]
        for u, a in itertools.product(range(1, 21), repeat=2):
            hits = sum(a * Fraction(g, v) >= u * Fraction(d, w) for w, v, d, g in shocks)
            self.assertEqual(mechanical(draws, u, a, 0), SCALE * hits // len(shocks))
        self.assertEqual(mechanical(draws, 1, 0, 75), 75)


if __name__ == "__main__":
    unittest.main()
