"""Independent path sums, exact reconstruction and the timing constraint."""

from collections import Counter
from fractions import Fraction as F
from itertools import product
from math import prod

import pytest
import timed
from motion import (
    ONE,
    THREE,
    TWO,
    WEATHER,
    accuracy,
    bounds,
    current,
    eighths,
    entry,
    evidence,
    family,
    frames,
    recover,
    stationary,
    visible,
)


def paths(p, steps):
    """Start at A and sum microscopic paths rather than iterating the reduced kernel."""
    observed = Counter()
    for states in product(range(3), repeat=steps):
        mass = prod(p[i][j] for i, j in zip((0, *states[:-1]), states, strict=True))
        observed[tuple(s != 0 for s in states)] += mass
    assert sum(observed.values()) == 1
    return observed


def test_coarse_records_agree_at_every_short_length():
    assert visible(WEATHER) == ((0, 1), (F(1, 4), F(3, 4)))
    for steps in range(1, 7):
        assert paths(ONE, steps) == paths(TWO, steps) == paths(THREE, steps)
    changed = eighths((4, 2, 2), (1, 5, 2), (2, 2, 4))
    with pytest.raises(ValueError, match="different"):
        visible(changed)
    assert paths(changed, 2) != paths(ONE, 2)


def test_three_marginals_recover_the_signed_current_across_the_whole_grid():
    grid = [F(i, 12) for i in range(13)]
    checked = 0
    for r, s, t in product(grid, repeat=3):
        p = family(r, s, t)
        a, b, c = stationary(p)
        j = current(p)
        assert a == F(1, 3) and a + b + c == 1
        assert j == b * p[1][2] - c * p[2][1] == c * p[2][0] - a * p[0][2]
        assert bounds(r) == ((r - 1) / 8, r / 8)
        assert (r - 1) / 8 <= j <= r / 8
        u, w = frames(p, 2), frames(p, 3)
        assert recover(r, u, w) == j
        assert (r > u) == (j > 0) and (r < u) == (j < 0)
        checked += 1
    assert checked == 2197


def test_same_first_two_proportions_do_not_pin_down_size():
    r = entry(TWO)
    other = family(r, F(3, 8), F(3, 8))
    assert [frames(TWO, k) for k in (1, 2)] == [frames(other, k) for k in (1, 2)]
    assert frames(TWO, 3) != frames(other, 3)
    assert current(TWO) == F(1, 24) and current(other) == F(3, 64)
    assert bounds(r) == (F(-1, 32), F(3, 32))
    with pytest.raises(ValueError, match="fixed point"):
        recover(F(1, 2), F(1, 2), 0)
    with pytest.raises(ValueError, match="compatible"):
        recover(F(1, 2), F(1, 3), 1)
    with pytest.raises(ValueError, match="probabilities"):
        recover(-1, 0, 1)


def test_sensor_noise_and_delay_reverse_the_preferred_label():
    assert accuracy(ONE, TWO, 1) == F(5, 8)
    assert accuracy(ONE, TWO, 2) == F(9, 16)
    wrong = (frames(TWO, 2) + 1 - frames(ONE, 2)) / 2
    assert wrong == F(7, 16)
    for k in range(1, 8):
        for flip, missing in product([F(0), F(1, 10), F(1, 2)], [F(0), F(1, 5), F(1)]):
            extra = (1 - 2 * flip) * (1 - missing) * abs(frames(ONE, k) - frames(TWO, k)) / 2
            assert accuracy(ONE, TWO, k, flip=flip, missing=missing) == F(1, 2) + extra
    assert (
        accuracy(TWO, THREE, 1, prior=F(1, 3)) == accuracy(TWO, THREE, 2, prior=F(1, 3)) == F(2, 3)
    )


def test_time_order_and_paid_pair():
    p = timed.experiment(TWO, THREE)
    initial = timed.State(3)
    assert "second" not in p.actions(initial)
    assert "first" not in p.actions(initial.observe("advance", "X"))
    assert "second" not in p.actions(initial.observe("advance", "A"))
    assert "second" in p.actions(initial.observe("advance", "X"))
    result = evidence()["timed_pair"]
    assert result["first_move"] == "first"
    assert result["one_paid_read"] == result["greedy"] == result["stop"] == F(2, 3)
    assert result["adaptive_accuracy"] == F(2, 3) + F(1, 32)
    assert result["expected_cost"] == F(1, 100) * (1 + F(9, 16))
    assert result["net_gain"] == F(1, 64)
    assert sum(result["paths"].values()) == 1
    assert timed.comparison(TWO, THREE, F(1, 50))["first_move"] == "two"
    assert timed.comparison(TWO, THREE, F(1, 50))["net_gain"] == 0
