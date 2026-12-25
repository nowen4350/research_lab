"""Check the inference rules independently of the archived measurements."""

from dataclasses import replace
from fractions import Fraction as F
from itertools import product

import actor_roster
import coding
import declines
import germanium
import pytest
import science
import world


def test_loss_against_every_completion():
    cells = {"00": [2, 1, 3], "01": [3, 2, 2]}
    for a, b in product(range(4), repeat=2):
        model = {"00": (F(a, 3), F(b, 3)), "01": (F(2, 5), F(1, 5))}
        left, right, delta, limits = declines.probability_loss(cells, model)
        assert left - right == delta
        totals = []
        for pos, neg in product(range(4), range(3)):
            total = F()
            for k, ones in zip(cells, [pos, neg], strict=True):
                xs, ys, missing = cells[k]
                p, q = model[k]
                for y in [0] * (xs + missing - ones) + [1] * (ys + ones):
                    total += (y - p) ** 2 - (y - q) ** 2
            totals.append(total / 13)
        assert limits == [min(totals), max(totals)]
    with pytest.raises(ValueError):
        declines.probability_loss({"00": [0, 0, 1]}, model)


def test_no_training_on_missing():
    cells = {k: [0, 0, 99] for k in declines.CELLS}
    cells["00"] = [1, 3, 0]
    pairs = declines.fit(cells)
    assert pairs["00"] == (F(2, 3), F(2, 3))
    assert pairs["01"] == (F(2, 3), F(1, 2))
    assert pairs["10"] == (F(1, 2), F(1, 2))


def test_changing_incumbents():
    a = {1, 2}
    assert not actor_roster.retention(a, [{1}, {2}])["any"]
    counts = actor_roster.retention(a, [{1, 2, 3}, {1, 2}])
    assert counts["all"] and counts["entrant"] and not counts["same"]
    panel = {(2014, 1): a, (2016, 1): a, (2025, 2): {1}}
    summary = actor_roster.transitions(panel, 2)
    assert summary["total"]["n"] == 2
    assert summary["total"]["absent_in_window"] == 2 and summary["total"]["any"] == 0


def test_actor_scope_and_location():
    dyad = dict(type_of_conflict="3", side_b_id="10", gwno_loc="1, 2", year="2025")
    rows = [
        dyad,
        dyad,
        dict(dyad, type_of_conflict="4", side_b_id="11", gwno_loc="1"),
        dict(dyad, type_of_conflict="2", side_b_id="61"),
    ]
    assert world.internal(rows) == {(2025, 1): {10, 11}, (2025, 2): {10}}
    with pytest.raises(ValueError):
        world.internal([dict(dyad, side_b_id="1,10")])


def test_fixed_coding_comparison():
    issue = coding.Issue("a", False, "complete", F(120), F(120), F(0), True, F(90))
    ai = replace(issue, allowed=True, actual=F(60), review=F(60))
    rows = [issue, issue, ai, ai, replace(issue, dev="b"), replace(ai, dev="b")]
    assert coding.portfolio(rows)["issues"] == [2, 2]
    assert coding.portfolio(rows)["exact"] == "2"
    assert coding.portfolio(rows, charge=True)["exact"] == "1"
    assert coding.portfolio(rows, minimum=1)["issues"] == [3, 3]
    assert coding.portfolio(rows, minimum=3)["median"] is None
    for missing in ("", "1/0", "NaN", "n/a"):
        assert not coding.eligible(replace(ai, actual=coding.minutes(missing)))
    assert not coding.eligible(replace(ai, status="unstarted"))


def test_effort_and_quality():
    for h, p, k in product(range(4), repeat=3):
        removed, share, check = map(lambda v: F(v, 3), (h, p, k))
        expected = 9
        cost = 1 - share * removed * (1 - check)
        if cost:
            expected = min(F(9), F(3, 4) / cost)
        service = science.workflow(removed, share, F(0), audit=check, quality=F(3, 4), other=F(9))
        assert F(service["max_service"]) == expected
    with pytest.raises(ValueError):
        science.workflow(2, 1, 0)


def test_whole_slots():
    for total, control, uses in product(range(1, 8), repeat=3):
        row = science.slot(total, 5, uses, control)
        budget = control * total
        assert row["whole"] * uses <= budget < (row["whole"] + 1) * uses
        minimum = row["needed_for_standard"]
        assert (minimum - 1) * total < 5 * uses <= minimum * total


def test_session_and_reuse_thresholds():
    assert science.sessions(200, 50, 200, 4000) == 80
    assert science.sessions(200, 50, 200, 50) == 1
    assert science.reuse(1000, 44000, 100000, 956) == 100
    assert science.reuse(1000, 44000, 100000, 957) < 100
    assert science.reuse(1000, 44000, 100000, 0) == F(25000, 11)
    with pytest.raises(ValueError):
        science.sessions(200, 50, 200, 0)
    with pytest.raises(ValueError):
        science.reuse(1000, 0, 100000, 0)


def test_min_error_is_sharp():
    # Independently intersect the admissible intervals at the witness and
    # just below it. Allow repeated quantities, repeated rates and exact ties.
    for values in product((1, 2, 4), repeat=6):
        rows = list(zip(values[:3], values[3:], strict=True))
        err, total = germanium.min_error(rows)

        def fits(t, reports=rows):
            endpoints = [(F(r - t, a), F(r + t, a)) for a, r in reports]
            return max(v[0] for v in endpoints) <= min(v[1] for v in endpoints)

        assert fits(err)
        assert total > 0 and max(abs(F(100 * a, total) - r) for a, r in rows) == err
        if err:
            assert not fits(err - F(1, 100000))
    with pytest.raises(ValueError, match="positive"):
        germanium.min_error([(1, 0)])


def test_moving_totals():
    first = germanium.bounds(2960, 10, F(1, 2))
    second = germanium.bounds(1436, 8, F(1, 2))
    assert first[0] < 30000 < first[1]
    assert 100 * second[1] < 68 * first[0]
    with pytest.raises(ValueError):
        germanium.bounds(35, 1, 1)
