"""Uncompressed decision trees, exact boundaries and deliberate failures."""

import json
from dataclasses import replace
from fractions import Fraction as Q

import pytest
from tariff_learning import (
    RESULTS,
    Experiment,
    audit,
    evaluate,
    exposure,
    persistence,
    read_game,
    solve,
)

CALIBRATION = read_game()
TOY = Experiment(
    (Q(-1, 8), Q(1)),
    (Q(-1, 10), Q(-1, 2)),
    (Q(3, 4), Q(1, 4)),
    (Q(3, 8), Q(5, 8)),
    (Q(1, 2), Q(1, 2)),
)


def full_tree(game, prior, fixed, horizon, noise):
    """Keep every path, including reports from waiting and from zero pressure."""

    def add_redraw(pair):
        return (*pair, prior * pair[0] + (1 - prior) * pair[1])

    actions = []
    for gain, reports in (
        ((0, 0), game.listed_wait),
        (game.zero, game.listed_zero),
        (game.immediate, game.listed_now),
    ):
        p = [(1 - noise) * x + noise * sum(reports) / 2 for x in reports]
        actions.append((add_redraw(gain), add_redraw(p)))

    nodes = 0

    def expand(n, mass):
        nonlocal nodes
        if n == 0:
            return 0
        nodes += 1
        candidates = []
        for gain, probs in actions:
            step = sum(m * g for m, g in zip(mass, gain, strict=True))
            yes = [m * p for m, p in zip(mass, probs, strict=True)]
            no = [a - b for a, b in zip(mass, yes, strict=True)]
            candidates.append(step + expand(n - 1, yes) + expand(n - 1, no))
        return max(candidates)

    best = expand(horizon, (fixed * prior, fixed * (1 - prior), 1 - fixed))
    assert nodes == (6**horizon - 1) // 5
    return best


def test_arbitrary_histories():
    checked = 0
    for game in (TOY, CALIBRATION):
        for p in (Q(0), Q(1, 2), Q(91, 100), Q(1)):
            for w in (Q(0), Q(7, 10), Q(1)):
                for noise in (Q(0), Q(1, 2), Q(1)):
                    result = solve(game, p, 4, noise, fixed=w)
                    assert result.gain == full_tree(game, p, w, 4, noise)
                    evaluate(game, p, result, noise, fixed=w)
                    checked += 1
    assert checked == 72


def test_switch_is_strict_and_delayed_reports_are_uninformative():
    p = Q(19, 20)
    short = solve(CALIBRATION, p, 83)
    long = solve(CALIBRATION, p, 84)
    assert not short.policy[0][0] and short.gain == 0
    assert long.policy[0][0] and long.gain > 0
    x, y = CALIBRATION.immediate
    assert p * x + (1 - p) * y == Q("-0.00057038971")
    # Force the first test, then start a fresh problem at each posterior.
    a, b = CALIBRATION.listed_now
    yes = p * a + (1 - p) * b

    def forced(n):
        up = solve(CALIBRATION, p * a / yes, n - 1)
        down = solve(CALIBRATION, p * (1 - a) / (1 - yes), n - 1)
        return p * x + (1 - p) * y + yes * up.gain + (1 - yes) * down.gain

    assert Q("-0.000023092") < forced(83) < Q("-0.000023091")
    assert forced(84) == long.gain and Q("0.000005261") < long.gain < Q("0.000005262")
    assert solve(CALIBRATION, p, 137, Q(1)).gain == 0
    assert solve(CALIBRATION, p, 137, Q(1, 2)).gain == 0
    assert solve(CALIBRATION, p, 137, fixed=Q(0)).gain == 0


def test_channel_and_payoff_link():
    a, k = CALIBRATION.dominance()
    assert a == Q(66367139, 200995986)
    assert k == Q(3558292633441127, 5385153880000000)
    assert CALIBRATION.listed_wait == (Q(".5809604698"),) * 2
    assert CALIBRATION.immediate == (Q("-.0012398805"), Q(".0121499353"))
    assert CALIBRATION.zero == (Q("-.000507757"), Q("-.0059210845"))
    for prob in (Q(0), Q(1), Q(19, 20)):
        i, j = CALIBRATION.listed_now, CALIBRATION.listed_zero
        first = prob * i[0] + (1 - prob) * i[1]
        shadow = prob * j[0] + (1 - prob) * j[1]
        assert shadow == a * (1 - first) + (1 - a) * k


def test_cutoff_and_both_sides():
    p = Q(19, 20)
    path = persistence(CALIBRATION, p, 137)
    assert len(path) == 4
    assert float(path[0][0]) == pytest.approx(0.7896611320)
    assert all(a[0] > b[0] for a, b in zip(path[:-1], path[1:], strict=True))
    cutoff, g, h = path[-1]
    assert g > 0 > h and cutoff * g + (1 - cutoff) * h == 0
    assert Q("0.70382547") < cutoff < Q("0.70382548")
    assert solve(CALIBRATION, p, 137, fixed=cutoff).gain == 0
    for w in (Q("0.70382547"), Q("0.70382548"), Q("0.75")):
        result = solve(CALIBRATION, p, 137, fixed=w)
        assert (result.gain > 0) == (w > cutoff)
        evaluate(CALIBRATION, p, result, fixed=w)
    w = Q(3, 4)
    mistaken = w * path[0][1] + (1 - w) * path[0][2]
    aware = solve(CALIBRATION, p, 137, fixed=w).gain
    assert Q("-0.00051384") < mistaken < Q("-0.00051383")
    assert Q("0.00025838") < aware < Q("0.00025839")


def test_posteriors_and_stored_results():
    s = solve(CALIBRATION, Q(19, 20), 137)
    assert sum(map(len, s.policy)) == 9453
    assert exposure(s, Q(0)) == (137, 1)
    assert exposure(s, Q(1))[0] < 10
    locked = json.loads(RESULTS.read_text())
    assert locked["fixed"][-1] == audit(CALIBRATION, Q(19, 20), 137)
    assert locked["fixed"][-1]["redraw_plan_gain"] < 0
    assert locked["thousand"]["rounds"] == 1000


def test_invalid_models_and_ties():
    for broken in (
        replace(TOY, listed_wait=(Q(1), Q(0))),
        replace(TOY, zero=(Q(2), Q(2))),
        replace(TOY, listed_zero=(Q(3, 4), Q(1, 4))),
        replace(TOY, listed_zero=(Q(1, 10), Q(1, 2))),
        replace(TOY, listed_now=(Q(1, 2), Q(1, 2))),
    ):
        with pytest.raises(ValueError):
            solve(broken, Q(1, 2), 3)
    with pytest.raises(ValueError):
        solve(TOY, Q(1, 2), 0)
    with pytest.raises(ValueError):
        solve(TOY, Q(1, 2), 1, fixed=Q(2))
    with pytest.raises(ValueError):
        persistence(TOY, Q(0), 2)
    assert solve(TOY, Q(8, 9), 1).policy == (bytes([0]),)
