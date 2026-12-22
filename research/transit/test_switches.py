from fractions import Fraction as F
from itertools import product

import pytest
from dispatch import FEE, rule
from switch_scores import difference, score
from switches import category, events, value


def test_recover_original_expected_value():
    for i in range(11):
        counts = [100 * int(i == j) for j in range(11)]
        pool = [10, 1, 3, 4, 20, 0, 1, 2, 4, 9, 7]
        model = rule(counts, pool)
        parts = events(counts, pool, model)
        assert sum(parts) <= 1 and min(parts) >= 0
        assert value(parts) == model["gain"]


def test_bounds_equal_both_possible_completed_differences():
    for default, reply, weight in product([False, True], [False, True], [1, -1, 0, F(-1, 4)]):
        model = {"default": default, "response": [reply]}
        a, b, c = difference(weight, model, 0, None)
        realized = []
        for late in (True, False):
            old = 3 * (late and not default) + int(default and not late)
            new = 3 * (late and not reply) + int(reply and not late)
            realized.append(weight * (old - new - FEE))
            assert difference(weight, model, 0, late) == (realized[-1], 0, 0)
        assert (a + b, a + c) == (min(realized), max(realized))
        assert difference(weight, model, None, True) == (-weight * FEE, 0, 0)
        assert category(model, None, None) == 4


def test_reject_changed_commitment_before_grading(monkeypatch, tmp_path):
    monkeypatch.setattr("switch_scores.prepare", lambda _: ({}, {}))
    with pytest.raises(ValueError, match="Forecast lock"):
        score(tmp_path)
