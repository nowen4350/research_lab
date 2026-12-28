"""Independent small enumerations and empirical checks of the applications."""

from collections import defaultdict
from fractions import Fraction as F
from itertools import product

import pytest
import world_check as w
from world_kernel import conditional


def test_histories():
    reviewed = w.histories_reviewed()
    assert len(reviewed) == 5 and "quiet" not in reviewed
    outcomes = []
    for h in reviewed:
        row = conditional(w.interaction(h), lambda e: (e.context.state, e.signal, e.intended))
        ((past, signal, intent),) = row
        assert signal == (True, True) and intent == "review"
        outcomes.append(past)
    assert len(set(outcomes)) == 5
    # Same recorded pair but different upstream state.
    assert set(reviewed) - set(w.histories_reviewed(isolate_test=True)) == {"test_input"}
    assert set(reviewed) - set(w.histories_reviewed(fix_relay=True)) == {"shared_relay"}
    assert w.histories_reviewed(isolate_test=True, fix_relay=True) == [
        "deliberate",
        "routine",
        "accident",
    ]


def test_observation_is_an_information_boundary():
    observed = []

    def rule(agent, signal):
        observed.append((agent, signal))
        return {"check": 2, None: 1}

    for h in w.HISTORIES[:-1]:
        events = w.interaction(h, receiver=w.replace(w.RECEIVER, policy=rule))
        assert conditional(events, lambda e: e.executed) == {"check": F(2, 3), None: F(1, 3)}
    assert observed == [("receiver", (True, True))] * 5


def test_sharp_by_enumerating_every_small_contingency_table():
    # Independent construction from nonnegative cells. Include empty strata.
    tables = defaultdict(set)
    for both, left, right, neither in product(range(4), repeat=4):
        n = both + left + right + neither
        if n <= 3:
            tables[w.Row(n, both + left, both + right)].add(both)
    checks = 0
    for t, f in product(tables, repeat=2):
        for k in range(8):
            fits = {x for x, y in product(tables[t], tables[f]) if x + y == k}
            bounds = w.bounds(t, f, k)
            assert fits == (set(range(bounds[0], bounds[1] + 1)) if bounds else set())
            for gain, cost in product(range(3), repeat=2):
                expected = bool(fits) and all(gain * x > cost * (k - x) for x in fits)
                assert w.robust(t, f, k, gain, cost) == expected
                checks += 1
    assert checks == 64800


def test_counts_and_strictness():
    with pytest.raises(ValueError):
        w.Row(1, 1, 2).interval()
    with pytest.raises(ValueError):
        w.PRESENT.table(7999)
    assert w.posterior(8100, 99) == F(900, 911)
    assert w.posterior(9000, 9900) == F(10, 21)
    assert w.bounds(w.PRESENT, w.ABSENT, 8199) == (8000, 8199)
    for k in range(18902):
        assert w.robust(w.PRESENT, w.ABSENT, k) == (8000 <= k < 16000)


def test_margins_match_lean_application():
    t, f = w.RAISED, w.BASELINE
    assert w.bounds(t, f, 282) == (204, 236)
    for x in range(204, 237):
        assert (w.trace_policy(t, f, (x, 282 - x)) > 0) == (x >= 226)
    for g, c in product(range(40), repeat=2):
        assert w.robust(t, f, 282, g, c) == (78 * c < 204 * g)
    assert not w.robust(t, f, 282, 1, 4)
    assert w.robust(t, f, 282, 1, 2)


def test_same_margins_change_the_sign():
    out = w.printer()
    assert F(out["score_independent"]) == F(236 * 249, 300) - 4 * F(143 * 78, 321)
    assert F(out["score_independent"]) > 0 > out["score_actual"] == -53
    assert out["score_low_flow"] == -63
    assert 0 < F(215, 282) - F(249, 327) < F(1, 1000)


def test_classifier_joint_bounds_by_explicit_error_sets():
    # Expand each marginal into nested or disjoint mistakes on the same image indices.
    sizes = [w.TOTAL - n for n in w.CORRECT]
    lo, hi = w.joint_interval(w.CORRECT, w.TOTAL)
    for nested, expected in [(True, hi), (False, lo)]:
        errors = set()
        for n in sizes:
            start = 0 if nested else len(errors)
            errors.update(range(start, start + n))
        assert w.TOTAL - len(errors) == expected
    assert (lo, hi) == (35258, 74107)
    assert w.joint_interval([1, 1, 1], 2) == (0, 1)


def test_filter_alignment():
    samples = [(t, t > 1, True, True) for t in range(6)]
    h = ([1, 3], [False, True])
    b = ([2, 5], [True, False])
    assert w.held(h, 0) is None
    assert w.held(h, 1) is False
    assert w.held(h, 2) is False
    assert w.held(h, 3) is True
    assert w.filtered(samples, h, b, 0) == dict(
        frames=4, raised=4, low_hit=3, low_false=0, pair_hit=2, pair_false=0
    )
    assert w.filtered(samples, h, b, 1)["pair_hit"] == 2
    for row in w.filtered_counts().values():
        assert row["low_hit"] - row["pair_hit"] == 50
        assert row["low_false"] == row["pair_false"]


def test_menu_differs_from_speed():
    assert [d.code for d in w.HUMAN if d.grams <= 200 and d.mode_hz > 100] == ["H4"]
    assert not w.screen(w.HUMAN, 21)
    assert w.screen(w.HUMAN, 21, mass=590) == (w.HUMAN[0],)
    assert w.screen(w.AUTO, 21) == w.AUTO
    assert len(w.screen(w.AUTO, 7)) == 1
    assert not w.screen(w.AUTO, 2)
    assert not w.screen(w.AUTO, 21, mass=199)
    # A new acceptable quote for the fourth human design removes the zero.
    quote = w.HUMAN[-1]._replace(days=5, usd=1100)
    assert w.screen(w.HUMAN + (quote,), 7) == (quote,)


def test_supplier_timing():
    out = w.brackets()
    assert out["week"] == dict(order="CNC", available="CNC")
    assert out["early_notice_week"] == dict(order=None, available=None)
    assert out["early_notice"] == dict(order="AM", available="AM")
    assert out["late_notice"] == dict(order="CNC", available=None)


def test_selective_measurement():
    data = w.brackets()
    assert data["mode_abs_errors_hz"] == [4, 5, 1]
    assert data["predicted_top"] == "AM-A6061" and data["observed_top"] == "CNC3"
    assert data["second_test_gain_n"] == 7424 - 6139
    assert sum(p.actual_n is None for p in w.PIECES) == 1
    assert sum(p.actual_hz is None for p in w.PIECES) == 1
