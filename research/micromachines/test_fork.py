"""Cross-check the branch planner using independent coin flips and the lab's VOI solver."""

import sys
from collections import Counter
from fractions import Fraction as F
from itertools import product
from pathlib import Path

import fork
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "value-of-information"))
try:
    from voi import Problem, State, World, action_values
finally:
    sys.path.pop(0)


def noise():
    return Counter(sum(bits) - 3 for bits in product((0, 1), repeat=6))


def emissions(center, error, reuse, blank):
    values = Counter()
    for delta, count in noise().items():
        for offset, weight in [(error, reuse), (delta, 2 - reuse)]:
            values["?"] += weight * count * blank
            values[str(center + offset)] += weight * count * (8 - blank)
    return +values


def worlds(layout, frame_reuse, side_reuse):
    # Build actual triples of potential signals. In the planning code only the
    # two margins are constructed, since the budget never reveals both follow-ups.
    mass = Counter()
    for s in [-1, 1]:
        prior = layout.positive if s > 0 else 6 - layout.positive
        for e, w in noise().items():
            frame = emissions(s * layout.x, e, frame_reuse, 1)
            side = emissions(s * layout.y, e, side_reuse, layout.missing)
            for first, m in [("?", 1), (str(s * layout.x + e), 7)]:
                for (x, u), (y, v) in product(frame.items(), side.items()):
                    mass[first, x, y, s] += prior * w * m * u * v
    assert sum(mass.values()) == 6 * 64 * 8 * (2 * 64 * 8) ** 2
    return mass


def test_layout_separation_and_mass():
    development, held = map(fork.layouts, [False, True])
    assert len(development) == 64 and len(held) == 32
    assert {(g.x, g.y) for g in held}.isdisjoint((g.x, g.y) for g in development)
    assert len({g.key for g in development + held}) == 96
    for layout in development:
        for view in ("frame", "side"):
            base = fork.joint(layout, view, 0)
            for r in (1, 2):
                current = fork.joint(layout, view, r)
                assert {k: fork.marginal(v) for k, v in current.items()} == {
                    k: fork.marginal(v) for k, v in base.items()
                }

                def second(d):
                    result = Counter()
                    for events in d.values():
                        for label, counts in events.items():
                            result[label] += sum(counts)
                    return result

                assert second(base) == second(current)
                assert sum(fork.marginal(current["?"])) * 8 == fork.MASS


@pytest.mark.parametrize(
    ("x", "y", "prior", "blank", "r", "s"),
    [
        (1, 0, 3, 1, 1, 0),
        (0, 2, 4, 4, 0, 1),
        (2, 2, 3, 1, 1, 1),
        (1, 2, 4, 1, 2, 2),
        (4, 1, 3, 4, 0, 0),
    ],
)
def test_independent_worlds_against_voi(x, y, prior, blank, r, s):
    layout = fork.Layout(x, y, prior, blank)
    assert layout in fork.layouts(False)
    raw = worlds(layout, r, s)
    expected = fork.strategies(layout)["informed"][f"{r}/{s}"]
    options = fork.actions(fork.joint(layout, "frame", r), fork.joint(layout, "side", s))
    assert set(expected) == {key[0] for key in raw}
    for signal, (action, replies) in expected.items():
        cases = tuple(
            World(
                w,
                {"frame": f, "side": side},
                {"unresolved": -25, "negative": -100 * int(b > 0), "positive": -100 * int(b < 0)},
            )
            for (first, f, side, b), w in raw.items()
            if first == signal
        )
        solver = action_values(Problem({"frame": 2, "side": 4}, cases))
        root = State(1)
        scores = solver(root)
        best = max(scores, key=scores.get)
        mass = sum(c.weight for c in cases) // 1024
        for option, (loss, _) in options[signal].items():
            key = option if option != "stop" else options[signal]["stop"][1]["stop"]
            assert F(-loss, mass) == scores[key]
        if best not in ("frame", "side"):
            assert action == "stop" and replies == {"stop": best}
        else:
            assert action == best
            assert set(replies) == {c.answers[action] for c in cases}
            for outcome, guess in replies.items():
                terminal = solver(root.observe(action, outcome))
                assert max(terminal, key=terminal.get) == guess


def test_calibration_view_when_both_errors_are_equal():
    layout = fork.Layout(1, 0, 3, 1)
    assert layout in fork.layouts(False)
    plans = fork.strategies(layout)["informed"]
    assert plans["1/0"]["0"][0] == "frame"
    act, replies = plans["1/2"]["0"]
    assert act == "side"
    assert replies == {"1": "negative", "-1": "positive", "?": "unresolved"}
    assert fork.decision(3, 1)[0] == "unresolved"
    assert fork.decision(1, 3)[0] == "unresolved"


def test_no_second_purchase_by_fixed_plan_and_invalid_parameters():
    layout = fork.Layout(3, 2, 3, 1)
    assert layout in fork.layouts(False)
    fixed = fork.strategies(layout)["frozen"]["fixed"]
    assert len({a for a, _ in fixed.values()}) == 1
    with pytest.raises(ValueError):
        fork.joint(layout, "side", 3)
    with pytest.raises(ValueError):
        fork.choose({"?": {}}, "missing")
