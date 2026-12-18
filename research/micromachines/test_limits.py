"""Check tracker scores against joint observations and a known time optimum."""

from collections import Counter
from fractions import Fraction as F

import fork
import limits
import pytest
from fork_scores import evaluate, example, run
from test_fork import worlds


def test_every_frozen_plan_against_joint_signals():
    policies = fork.frozen()
    checks = 0
    for cell in fork.layouts(True):
        rules = policies[cell.key]
        for r, s in fork.STRESS:
            joint = worlds(cell, r, s)
            frame, side = fork.joint(cell, "frame", r), fork.joint(cell, "side", s)
            informed = rules["informed"][f"{r}/{s}"]
            for plan in [*rules["frozen"].values(), informed]:
                tally = Counter()
                for (signal, x, y, branch), weight in joint.items():
                    action, replies = plan[signal]
                    outcome = {"frame": x, "side": y, "stop": "stop"}[action]
                    guess = replies[outcome]
                    tally[action] += weight
                    if outcome == "?":
                        tally["blank"] += weight
                    if guess == "unresolved":
                        tally[guess] += weight
                    elif (guess == "positive") == (branch == 1):
                        tally["correct"] += weight
                    else:
                        tally["wrong"] += weight
                actual = evaluate(plan, frame, side)
                # The joint representation includes the unused view's 128 * 8 possibilities.
                for key in ("stop", "frame", "side", "blank", "unresolved", "correct", "wrong"):
                    assert tally[key] == actual[key] * 1024
                checks += 1
    assert checks == 2304


def test_view_with_no_direct_signal():
    assert example(1, 0, "0", 1, 0)["purchase"] == "frame"
    shared = example(1, 0, "0", 1, 2)
    assert shared["purchase"] == "side" and shared["loss"]["side"] == 4 + 25 / 8
    with pytest.raises(ValueError, match="coincide"):
        example(0, 0, "0", 0, 0)
    with pytest.raises(ValueError, match="reading"):
        example(1, 0, "8", 0, 0)
    with pytest.raises(ValueError, match="Empty"):
        run([], {})


@pytest.mark.parametrize("constraints", [1, 2, 4])
def test_minimum_time_with_duplicated_limits(constraints):
    def option(time, wrong, unresolved):
        return limits.Column(time, (1,) + (wrong, unresolved) * constraints, {})

    baseline = option(8, 1, 1)
    # Each free rule may have weight at most 1/3. Of the remaining choices,
    # the six-tick rule is faster and leaves both limits untouched.
    options = [baseline, option(0, 3, 0), option(0, 0, 3), option(6, 0, 0)]

    def best(prices):
        def penalized(c):
            return c.ticks + sum(a * p for a, p in zip(c.counts[1:], prices, strict=True))

        return min(options, key=penalized)

    mix, prices, bound = limits.minimum_time(baseline, best)
    assert bound == 2
    assert [w for w, c in mix] == [F(1, 3)] * 3
    assert sum(prices[::2]) == sum(prices[1::2]) == 2
    assert min(prices) >= 0


def test_development_grid_and_outside_example():
    cells = fork.layouts(False)
    signals = limits.observations(cells)
    fixed = {g.key: fork.strategies(g)["frozen"]["fixed"] for g in cells}
    report = limits.separate(cells, signals, fixed)
    assert len(signals) == 64 and report["setting_scenarios_changed"] == 0
    other = limits.counterexample()
    assert other["setting_scenario_violations"] == 0
    assert F(other["minimum_ticks"]) < F(other["shortcut"]["ticks"])
    with pytest.raises(ValueError, match="No tracker"):
        limits.optimize({}, limits.CORNERS, {})


def test_replaying_separate_limits_and_aggregate_limits():
    result = limits.run()
    assert result["skip_unchanged"]["skipped"] == 312
    assert result["per_setting_all_rates"]["minimum_ticks"] == "3405/8192"
    assert result["per_setting_all_rates"]["setting_scenarios_changed"] == 0
    assert result["all_rates"]["rates_exceeding_either_limit"] == []
    assert result["all_rates"]["setting_scenario_violations"] == 18
    assert len(result["reference_only"]["rates_exceeding_either_limit"]) == 7
    for key in ("reference_only", "all_rates"):
        assert sum(map(F, result[key]["weights"])) == 1
