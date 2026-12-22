from fractions import Fraction as F
from graphlib import CycleError

import pytest
from observation_graph import Node, decide, enumerate_states
from observe import industrial, run, sensors
from signals import risks
from voi import CASES, Problem, State, action_values


@pytest.mark.parametrize("evidence", [{}, {"emissions": 32}])
def test_previous_balance(evidence):
    reference = risks(dict(exports=6, imports=1, **evidence))
    r = run("industrial", evidence, 1, 0)
    assert r["states"] == reference["n"]
    assert sum(r["posterior"].values()) == 1
    assert round(float(-r["utility"]), 5) == reference["risk"]["prior"]
    for k, gain in r["gains"].items():
        assert round(float(-r["utility"] - gain), 5) == reference["risk"][k]


@pytest.mark.parametrize("budget", [0, 1, 2])
def test_shipment(budget):
    r = run("shipment", {}, budget, None)
    scores = action_values(Problem.load(CASES["supply"]))(State(budget))
    assert r["choice"] == max(scores, key=scores.get)
    assert r["utility"] + r["gain"] == max(scores.values())
    if budget:
        assert sum(b["probability"] for b in r["branches"]) == 1


def test_copy_and_independent_sensor():
    nodes, reward = sensors()

    def infer(**evidence):
        return decide(nodes, "truth", evidence, 1, reward)

    assert infer(first=1)["posterior"][1] == infer(first=1, copy=1)["posterior"][1] == F(3, 4)
    assert infer(first=1, second=1)["posterior"][1] == F(9, 10)
    assert infer(first=1)["choice"] == "one"
    with pytest.raises(ValueError, match="impossible"):
        infer(first=0, copy=1)


def test_cost_and_information_boundaries():
    r = run("industrial", {}, 1, 2)
    assert r["choice"] == r["stop"] and r["gain"] == 0
    for evidence in [{"output": 5}, {"load": True}, {"foo": 1}]:
        with pytest.raises(ValueError):
            run("industrial", evidence, 1, 0)
    with pytest.raises(ValueError, match="limit"):
        enumerate_states(industrial(), {}, limit=1)


def test_invalid_graph():
    with pytest.raises(CycleError):
        enumerate_states({"a": Node(("a",), lambda a: {a: 1}, "loop")}, {})
    for node in [
        Node(("missing",), lambda a: {a: 1}, "bad"),
        Node((), lambda: {0: -1}, "bad"),
        Node((), lambda: {0: 1}, "bad", -1),
    ]:
        with pytest.raises(ValueError):
            enumerate_states({"a": node}, {})


def test_optional_second_measurement():
    plan = run("industrial", {}, 2, F(1, 10))
    assert plan["choice"] == "load"
    stops = {b["answer"]: b["probability"] for b in plan["branches"] if b["next"] != "other"}
    assert set(stops) == {8, 9, 27, 28}
    assert sum(stops.values()) == F(8, 270)
    assert plan["gain"] - plan["gains"]["domestic"] == F(8, 270) / 10
    for load in stops:
        assert len(run("industrial", {"load": load}, 1, F(1, 10))["posterior"]) == 1
