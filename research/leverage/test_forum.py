"""Compare the closed forms to direct expected payoffs, including mixed responses."""

from fractions import Fraction as Q
from itertools import product

import pytest
from forum import INPUT, OUTPUT, calculate, game, overlap, survey

from data.evidence import read


def test_repeated_result():
    assert calculate(read(INPUT)) == read(OUTPUT)
    assert survey([7180, 6420, 8320]) == {
        "apec_and_reject": [3600, 6420],
        "apec_and_oppose": [5500, 7180],
        "rounding_low": [3590, 5490],
        "conditional_majority_slack": 5,
        "stress_low": [2992, 4892],
    }
    assert survey([7180, 6400, 8320])["conditional_majority_slack"] < 0


def test_joint_support():
    for n in range(1, 10):
        for a, b in product(range(n + 1), repeat=2):
            possible = [x for x in range(n + 1) if min(a - x, b - x, n - a - b + x) >= 0]
            assert overlap(a, b, n) == [min(possible), max(possible)]
    with pytest.raises(ValueError):
        overlap(-1, 10)


def test_actual_best_responses():
    # Directly compare utility from each action to a mixed choice, before conditioning.
    grid = [Q(i, 8) for i in range(9)]
    count = 0
    for p in (Q(1, 3), Q(1, 10), Q(1, 2)):
        for gain in (Q(5), Q(13, 2), Q(7), Q(15, 2), Q(9)):
            ok = []
            for x, y in product(grid, repeat=2):
                send = gain + 2 * y
                engage = x * send + (1 - x) * 8
                wait = -5 * p * x
                buy = -(1 - p + p * x)
                reply = y * wait + (1 - y) * buy
                if engage >= max(send, 8) and reply >= max(wait, buy):
                    ok.append((x, 1 - y))
                count += 1
            eq = game(gain, prior=p)
            assert ok == [(Q(eq["firm_participation"]), Q(eq["backup_given_participation"]))]
    assert count == 1215


def test_information_and_role_of_selection():
    a, b = [game(g) for g in (Q(13, 2), Q(15, 2))]
    assert a["participation"] == b["participation"] == "5/6"
    assert a["firm_given_participation"] == b["firm_given_participation"] == "1/5"
    assert (a["backup_given_participation"], b["backup_given_participation"]) == ("1/4", "3/4")
    assert (a["total_backup"], b["total_backup"]) == ("3/8", "19/24")
    assert a["expected_cost"] == b["expected_cost"] == "1"
    for g in (3, 6, 8):
        with pytest.raises(ValueError):
            game(g)
    with pytest.raises(ValueError):
        game(7, prior=Q(1, 5))
