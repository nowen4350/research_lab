"""Use the lab's exact planner with a time window for each measurement."""

import sys
from fractions import Fraction as F
from math import lcm
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "value-of-information"))
try:
    from voi import Problem, State, World, evaluate, planner
finally:
    sys.path.pop(0)

PRICE = F(1, 100)


class Timed(Problem):
    """Advancing the free clock closes the first window. Only a second X can be read."""

    def actions(self, state):
        permitted = super().actions(state)
        seen = dict(state.seen)
        if "advance" not in seen:
            return tuple(action for action in permitted if action != "second")
        return tuple(
            action
            for action in permitted
            if action not in self.costs or (action == "second" and seen["advance"] == "X")
        )


def experiment(left, right, price=PRICE):
    """Start immediately after departure from A. Give the second model prior probability 1/3."""
    paths = []
    for name, p, prior in (("two", left, F(2, 3)), ("three", right, F(1, 3))):
        for i in [1, 2]:
            for j in [0, 1, 2]:
                probability = prior * p[0][i] / (1 - p[0][0]) * p[i][j]
                if probability:
                    answers = {
                        "first": "ABC"[i],
                        "advance": "X" if j else "A",
                        "second": "ABC"[j],
                    }
                    paths.append(
                        (
                            probability,
                            answers,
                            {"two": int(name == "two"), "three": int(name == "three")},
                        )
                    )
    if sum(row[0] for row in paths) != 1:
        raise ValueError("Incomplete trajectories")
    common = lcm(*(prob.denominator for prob, _, _ in paths))
    worlds = tuple(World(int(prob * common), answers, utility) for prob, answers, utility in paths)
    return Timed({"first": price, "advance": 0, "second": price}, worlds)


def comparison(left, right, price=PRICE):
    problem = experiment(left, right, price)
    exact = planner(problem)
    baseline = evaluate(problem, 0, exact)
    one = evaluate(problem, 2, exact)  # Either read now or advance and read after another X.
    pair = evaluate(problem, 3, exact)
    greedy = evaluate(problem, 3, planner(problem, greedy=True))
    return {
        "price": price,
        "stop": baseline.net,
        "one_paid_read": one.net,
        "greedy": greedy.net,
        "first_move": exact(State(3)),
        "adaptive_accuracy": pair.net + pair.cost,
        "expected_cost": pair.cost,
        "net_gain": pair.net - baseline.net,
        "paths": {" ".join(k): v for k, v in sorted(pair.paths.items())},
    }
