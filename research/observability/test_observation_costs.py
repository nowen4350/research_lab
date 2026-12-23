"""Exact sensitivity of the two-check industrial example. See graph.md."""

from dataclasses import replace
from fractions import Fraction as F

import pytest
from observation_graph import Node, decide
from observe import industrial

EDGE = F(2, 675)
TIE = F(1, 137)


def gains(error, extra_fee):
    nodes = industrial()
    # Emissions follow physical load. Only the reading offered to the planner is noisy.
    nodes["load"] = replace(nodes["load"], cost=None)

    def read(load):
        n, d = error.as_integer_ratio()
        if not n:
            return {load: 1}
        return {load - 1: n, load: 2 * (d - n), load + 1: n}

    nodes["meter"] = Node(("load",), read, "synthetic symmetric error", F(1, 10) + extra_fee)

    def payoff(output):
        return {f"order {i}": -abs(output - i) for i in range(11)}

    plan = decide(nodes, "output", {"imports": 1, "exports": 6}, 2, payoff)
    assert plan["utility"] == -F(4, 3)
    return plan["gains"]


@pytest.mark.parametrize("error", [F(0), TIE, F(1, 100)])
def test_meter_error(error):
    # Endpoints and the interior tie certify a straight line by convexity.
    scores = gains(error, 0)
    assert scores["domestic"] == scores["stock"] == F(17, 15)
    assert scores["meter"] - scores["domestic"] == EDGE * (1 - 137 * error)
    assert scores["other"] <= scores["domestic"]
    assert scores["emissions"] < scores["domestic"]


@pytest.mark.parametrize("premium", [EDGE, F(3, 1000)])
def test_meter_fee(premium):
    scores = gains(F(0), premium)
    assert scores["domestic"] == scores["stock"] == max(scores.values()) == F(17, 15)
    assert scores["meter"] - scores["domestic"] == EDGE - premium
