"""Analytic checks for the three fixtures plus small generated decision problems."""

import subprocess
import sys
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from random import Random

import pytest
from overlap import patient
from voi import CASES, Problem, State, World, action_values, evaluate, learn, planner

HERE = Path(__file__).parent


def case(name):
    return Problem.load(CASES[name])


def test_patient_example_and_adaptive_followup():
    p = case("patient")
    values = action_values(p)
    assert values(State(0)) == {"continue": 0, "change": -4}
    assert values(State(1)) == {"continue": 0, "change": -4, "report": -F(1, 5), "note": F(3, 10)}
    result = evaluate(p, 2, planner(p))
    assert result.paths == {
        ("note=positive", "report=uncertain", "change"): F(3, 40),
        ("note=positive", "report=excluded", "continue"): F(1, 40),
        ("note=negative", "continue"): F(36, 40),
    }
    assert result.questions == F(11, 10)
    assert result.cost == F(22, 100)
    assert result.net == 10 * F(3, 40) - result.cost == F(53, 100)


def test_given_updates_weights_without_charging_for_old_evidence():
    p = case("patient").given({"note": "positive"})
    assert list(p.costs) == ["report"]
    assert evaluate(p, 0, planner(p)).net == 5
    assert evaluate(p, 1, planner(p)).net == F(73, 10)
    done = p.given({"report": "excluded"})
    assert not done.costs
    assert planner(done)(State(2)) == "continue"


def test_overlap_changes_only_joint_evidence():
    def margins(p):
        total = sum(w.weight for w in p.worlds)
        table = {}
        for w in p.worlds:
            for q, answer in w.answers.items():
                key = q, answer, w.utility["change"]
                table[key] = table.get(key, 0) + F(w.weight, total)
        return table

    original = case("patient")
    for caught in range(101):
        p = patient(caught)
        assert margins(p) == margins(original)
        policy = planner(p)
        assert evaluate(p, 1, policy).net == F(3, 10)
        two = evaluate(p, 2, policy)
        # Each resolved error avoids 10 units of harm in one of 4,000 cases.
        assert two.net == F(3, 10) + max(0, F(caught, 400) - F(2, 100))
        assert two.questions == (F(11, 10) if caught > 8 else 1)
    full = patient(100)
    assert evaluate(full, 2, planner(full)) == evaluate(original, 2, planner(original))


def test_supply_optimal_first_question_changes_with_budget():
    p = case("supply")
    best = planner(p)
    assert [best(State(i)) for i in range(3)] == ["wait", "call", "tracking"]
    assert evaluate(p, 2, planner(p, greedy=True)).net == F(26, 10)
    result = evaluate(p, 2, best)
    assert evaluate(p, 1, best).net == F(1)  # Other endpoint of Studies.Supply.delay_budget
    assert result.net == F(31, 10)
    assert result.cost == F(1, 2) + F(4, 10)


def test_two_individually_unprofitable_questions_can_pay_together():
    p = case("rounding")
    assert evaluate(p, 1, planner(p)).questions == 0
    assert evaluate(p, 2, planner(p, greedy=True)).net == 0
    assert evaluate(p, 2, planner(p)).net == F(8, 2) - 1


def test_redundant_observations_and_ties():
    p = Problem(
        {"q": 0, "copy": 0},
        (
            World(1, {"q": "yes", "copy": "yes"}, {"a": 1, "b": 0}),
            World(1, {"q": "no", "copy": "no"}, {"a": 0, "b": 1}),
        ),
    )
    result = evaluate(p, 2, planner(p))
    assert result.net == 1 and result.questions == 1
    with pytest.raises(ValueError, match="impossible"):
        p.given({"q": "yes", "copy": "no"})


def test_policy_cannot_query_twice_or_overrun_budget():
    p = case("patient")
    for limit in (0, 1, 2):
        with pytest.raises(ValueError, match="Unavailable"):
            evaluate(p, limit, lambda state: "report")


def test_learned_policy_is_seeded_and_uses_visible_evidence():
    p = case("rounding")
    score = evaluate(p, 2, learn(p, 2, 5000, seed=7))
    assert score == evaluate(p, 2, learn(p, 2, 5000, seed=7))
    assert score.net == 3


@pytest.mark.parametrize(
    "bad",
    [
        World(0, {"q": "x"}, {"a": 1}),
        World(1, {}, {"a": 1}),
        World(1, {"q": "x"}, {"q": 1}),
        World(1, {"q": "x"}, {}),
        World(1, {"q": "x"}, {"a": float("nan")}),
        World(1, {"q": "x"}, [1, 2]),
    ],
)
def test_invalid_models_fail_before_planning(bad):
    with pytest.raises(ValueError):
        Problem({"q": 1}, (bad,))


def test_single_question_against_all_fixed_response_rules():
    # Exhaustive alternative to the Bellman recursion on randomly generated utilities.
    rng = Random(101)
    for _ in range(50):
        worlds = tuple(
            World(
                rng.randint(1, 5),
                {"q": str(i % 2)},
                {"a": rng.randint(-5, 5), "b": rng.randint(-5, 5)},
            )
            for i in range(5)
        )
        p = Problem({"q": F(rng.randint(0, 8), 4)}, worlds)
        total = sum(w.weight for w in worlds)
        payoffs = [sum(w.weight * w.utility[a] for w in worlds) for a in ("a", "b")]
        for pair in product(("a", "b"), repeat=2):
            gross = sum(w.weight * w.utility[pair[int(w.answers["q"])]] for w in worlds)
            payoffs.append(gross - total * p.costs["q"])
        assert evaluate(p, 1, planner(p)).net == F(max(payoffs), total)


def test_command_reports_conditional_gain_and_rejects_impossible_evidence():
    cmd = [sys.executable, str(HERE), "patient", "--given", "note=positive"]
    out = subprocess.check_output(cmd, text=True)
    assert "stop now = 5.00" in out and "2.30" in out
    invalid = subprocess.run([*cmd, "--given", "report=other"], text=True, capture_output=True)
    assert invalid.returncode != 0 and "impossible" in invalid.stderr


def test_custom_case_can_use_fractional_payoffs_and_stop_at_a_tie(tmp_path):
    case_path = tmp_path / "fractional.json"
    case_path.write_text(
        '{"costs":{"q":0.1}, "worlds":['
        '{"weight":1, "answers":{"q":"x"}, "utility":{"a":0.3,"b":0.1}},'
        '{"weight":1, "answers":{"q":"y"}, "utility":{"a":0.1,"b":0.3}}]}'
    )
    p = Problem.load(case_path)
    assert action_values(p)(State(1)) == dict.fromkeys(["a", "b", "q"], F(1, 5))
    assert evaluate(p, 1, planner(p)).questions == 0


def test_record_availability_changes_the_optimal_lookup():
    from missing import example

    reversals = []
    for percent in range(101):
        c = F(percent, 100)
        kept = action_values(example(percent, collapse=False))(State(1))
        folded = action_values(example(percent, collapse=True))(State(1))
        assert kept["review"] == folded["review"] == 67
        assert kept["record"] == 60 + 30 * c - 2
        assert folded["record"] == max(60, 40 + 50 * c) - 2
        if kept["record"] > 67 > folded["record"]:
            reversals.append(percent)
    assert reversals == list(range(31, 58))
    assert planner(example(50, collapse=False))(State(1)) == "record"
    assert planner(example(50, collapse=True))(State(1)) == "review"
