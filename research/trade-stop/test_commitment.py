"""Independent checks of the question, action timing and physical quantities."""

import json
from fractions import Fraction
from itertools import combinations

import order_commitment as model
import pytest
from posterior import exact, feasible


def test_all_menus_need_only_one_report():
    for k, j in model.STATES:
        deliver = {t for t in model.SPLITS if model.completes(model.mix(t), k, j)}
        assert bool(deliver) == feasible(k, j)
        for n in range(1, 9):
            for menu in combinations(model.SPLITS, n):
                copper = max((t for t in menu if t <= k), default=None)
                steel = min((t for t in menu if 11 - t <= j), default=None)
                assert (copper in deliver) == bool(deliver.intersection(menu)) == (steel in deliver)


def test_reject_wrong_decision_even_when_a_bound_agrees():
    tables = model.laws()
    low = tables["least_favorable"]
    assert model.decide(low, "none", "miss")[0] == model.decide(low, "both", "miss")[0]
    assert model.decide(low, "both", "miss")[0] == Fraction(172, 969)
    iid = tables["independent"]
    early, fixed = model.decide(iid, "none", "miss")
    late, informed = model.decide(iid, "both", "miss")
    assert len(fixed) == 1 and len(informed) == 289
    assert 1 - late == exact()["independent"] > 1 - early
    assert early == Fraction(53299, 312987)
    assert all(
        1 - model.decide(table, "none", "miss")[0] >= Fraction(797, 969)
        for table in tables.values()
    )


def test_crossing_is_exact_not_rounded():
    record = json.loads(model.OUT.read_text())
    three, four = record["menus"][2:4]
    assert three["mass"] * 100 < 95 * record["total"] <= four["mass"] * 100
    assert f"{three['mass'] / record['total']:.1%}" == "95.0%"
    assert len(model.plans()) == 8605


def fits(a, q, c, s):
    # Use as many A units as steel, the commitment and the order allow.
    x = min(a, q, (s - 7230 * q) // 5250)
    y = q - x
    return x >= 0 and y <= model.ORDER - a and 6070 * x + 6790 * y <= c


def test_integer_capacity_and_cancellation_boundaries():
    for k, j in model.STATES:
        c, s = model.stocks(k, j)
        best = model.capacity(c, s)
        assert (best == model.ORDER) == feasible(k, j)
        for a in (0, *model.plans()[::127], 532952, model.ORDER):
            q = model.ORDER - model.cancellations(a, c, s, best)
            assert fits(a, q, c, s)
            assert not fits(a, q + 1, c, s)


def test_unit_results_by_direct_feasibility():
    table = model.laws()["independent"]
    # Search for the first feasible quantity from above, ignoring cancellation formulas.
    # Independently check every unrestricted optimum and the published fixed plan.
    losses = [0, 0]
    for (k, j), mass in table.items():
        c, s = model.stocks(k, j)
        q = model.ORDER
        while True:
            x = min(q, (s - 7230 * q) // 5250)
            if 6070 * x + 6790 * (q - x) <= c:
                break
            q -= 1
        losses[0] += mass * (model.ORDER - q)
        while not fits(532952, q, c, s):
            q -= 1
        losses[1] += mass * (model.ORDER - q)
    assert [Fraction(n, sum(table.values())) for n in losses] == [
        Fraction(215952620, 46009089),
        Fraction(155236502, 2706417),
    ]


def test_loss_changes_which_report_can_be_skipped():
    rows = json.loads(model.OUT.read_text())["decisions"]
    risks = {
        (r["signal"], r["loss"]): Fraction(r["expected_loss"])
        for r in rows
        if r["law"] == "independent"
    }
    assert risks["copper", "miss"] == risks["steel", "miss"] == risks["both", "miss"]
    assert risks["none", "unbuilt"] > risks["copper", "unbuilt"] > risks["steel", "unbuilt"]
    assert risks["steel", "unbuilt"] > risks["both", "unbuilt"]


def test_swapped_question_and_stale_pruning_hint():
    record = json.loads(model.OUT.read_text())
    note = model.OUT.with_suffix(".md").read_text()
    model.check_note(record, note)
    for edit in (
        note.replace("82.97%", "97.26%"),
        note.replace("Fixed mix | Copper known", "Copper known | Fixed mix"),
        note.replace("20.48", "4.69"),
    ):
        with pytest.raises(ValueError, match="pairing"):
            model.check_note(record, edit)


def test_guarded_rule_against_an_informed_sender():
    result = model.report_game(model.laws()["independent"])
    assert result == {"trusting": 267935283, "guarded": 395711658}
    assert Fraction(result["trusting"], sum(model.WEIGHTS) ** 2) == Fraction(11, 17)
    # Reporting one extra need not defeat both policies in the same state.
    assert model.completes(model.mix(5), 5, 6)
    assert not model.completes(model.mix(6), 5, 6)
    assert not model.completes(model.mix(4), 5, 6)
