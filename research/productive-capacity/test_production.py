from fractions import Fraction as F
from itertools import product

from production import DESIGNS, copper, loss_kwh, run, software


def test_flows():
    for lead, opening, sub in product((1, 3, 6, 13), (0, 230, 460), (True, False)):
        stock, orders = opening, 0
        for row in copper(lead, sub, opening)[0]:
            assert 0 <= row["built"] <= 3
            stock += row["receipts"] - row["built"] * DESIGNS[row["design"]][0]
            orders += 2 - row["built"]
            assert stock == row["kg"] >= 0 and orders == row["backlog"] >= 0
        assert copper(lead, sub, opening, shock=False)[1]["late_unit_weeks"] == 0


def test_thresholds():
    assert [copper(t)[1]["late_unit_weeks"] for t in (1, 3, 6, 13)] == [0, 12, 24, 42]
    assert [copper(6, s, 460)[1]["late_unit_weeks"] for s in (False, True)] == [9, 4]
    assert loss_kwh("AA") - loss_kwh("CC") == F("1114.1625")


def test_rebound():
    assert software(40, 20, 2)["spending"] == 10000
    for capacity in (199, 200, 201):
        out = software(0, 10, 2, budget=capacity * 10)
        assert out["demand"] == 400 and out["filled"] == capacity
        assert (out["spending"] > 10000) == (capacity > 200)
    assert software(0, 30, 2)["filled"] == F(250, 3)
    assert software(0, 10, 0)["filled"] == 100
    assert len(run()["software"]) == 48
