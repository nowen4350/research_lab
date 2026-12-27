import json
from dataclasses import replace
from fractions import Fraction as F
from itertools import product

import pytest

from research.leverage.collective import outcome
from research.leverage.dispute import (
    Authority,
    Basis,
    Capacity,
    Case,
    Option,
    Terms,
    Worker,
    resolve,
)
from research.leverage.outside import (
    HERE,
    RESULT,
    Factory,
    Shift,
    _encode,
    cohorts,
    custom,
    experiments,
    population,
)

TERMS = Terms(100, 100, 20, 8)
UNIT = Basis("lot", 1)
ZERO = Option(UNIT, 0, 0)


def test_steady_day():
    for fast, reviewers, kits, prior, eligible in product(
        (False, True), range(0, 23, 2), (0, 12, 15, 25), (0, 12, 22), (0, 1, 4, 30)
    ):
        c, flow = Shift(fast, reviewers, kits, prior, eligible).run()
        assert flow["released"] == min(reviewers, 20 if fast else 12)
        assert flow["upstream_backlog"] + flow["released"] == 24
        assert c.installed + flow["awaiting_kits"] == flow["released"]
        assert c.installed + flow["unused_kits"] == kits
        assert c.available + flow["prior_served"] <= c.installed
        assert c.available == max(min(eligible, min(flow["released"], kits) - prior), 0)
        assert c.price(4, 3).value == max(0, 4 * c.available - 3)


def test_old_game_embeds_exactly():
    for b, h, s, cost, k in product(range(1, 4), range(4), range(5), range(5), range(5)):
        p = F(k, 4)
        r = resolve(Terms(b, h, s, cost), [Case("a", 1, ZERO, Authority(1, p), 1)])
        branch, force = outcome(b, h, s, cost, p)
        assert (r.demands, r.paths["force"], r.paths["concede"]) == (
            int(branch != "ordinary"),
            force,
            int(branch == "yield"),
        )


def test_terminal_payoffs_under_hidden_joint_states():
    # Directly value complete terminal branches for each player, without
    # using the effective charge, threshold, or a product of marginal means.
    for x, y, v, z, k, weight in product(
        (0, F(1, 4), F(1, 2), 1),
        (0, F(1, 3), 1),
        (0, 12, 13, 120),
        (0, 8, 64, 100),
        (0, F(1, 2), 1),
        (F(1, 4), F(1, 2), F(3, 4)),
    ):
        samples = [(weight, x, v, k), (1 - weight, y, z, 1 - k)]
        rows = [Case("u", a, Option(UNIT, 1, r), Authority(p, 1), q) for a, p, r, q in samples]
        claimant = sum(a * (p * (-100) + (1 - p) * 100) for a, p, _, _ in samples)
        owner = (
            sum(
                a * (p * (100 - 20 - 8) + (1 - p) * (q * (r - 8) + (1 - q) * (-8)))
                for a, p, r, q in samples
            )
            if claimant > 0
            else 100 - 8
        )
        outside = weight * v + (1 - weight) * z
        invoke = owner > outside
        res = resolve(TERMS, rows)
        assert res.demands == invoke
        assert res.paths["force"] == (
            sum(a * p for a, p, _, _ in samples) if invoke and claimant > 0 else 0
        )
        assert res.paths["retry"] == (
            sum(a * (1 - p) * q for a, p, r, q in samples if r > 0)
            if invoke and claimant > 0
            else 0
        )
        assert min(res.paths.values()) >= 0 and sum(res.paths.values()) == 1
        assert res.refusals + res.unexecuted == res.paths["hold"] + res.paths["retry"]
        assert res == resolve(TERMS, reversed(rows))


def test_timing_threshold_and_approval_chain():
    data = json.loads((HERE / "outside-example.json").read_text())
    tie = custom(data)
    assert tie["paths"]["replace"] == 1
    assert tie["replacement_units"] == 4
    for eps in (-F(1, 10000), F(1, 10000)):
        data["states"][0]["retry"] = str(F(4, 39) + eps)
        result = custom(data)
        assert result["demands"] == (eps > 0)
    assert result["refusals"] == F(1, 2)
    assert result["unexecuted"] == result["paths"]["force"] == F(1, 4)
    data["states"][0]["approve"] = 1
    data["states"][0]["execute_if_approved"] = "1/4"
    changed = custom(data)
    assert result["paths"] == changed["paths"]
    assert changed["refusals"] == 0 and changed["unexecuted"] == F(3, 4)


def test_coupling_boundary_and_averaging_error():
    for t in range(13):
        a = F(t, 24)
        b = F(1, 2) - a
        cells = [(a, 4, 64), (b, 1, 64), (b, 4, 0), (a, 1, 0)]
        rows = [
            Case("u", w, Option(UNIT, 1, r), Authority(F(p, 10), 1), 1) for w, p, r in cells if w
        ]
        res = resolve(TERMS, rows)
        d = res.choices["u"]
        assert (d.outside, d.response) == (32, F(1, 4))
        assert res.demands == (t < 11)
        assert res.paths["force"] == (F(1, 4) if t < 11 else 0)
        assert d.recovery == F(144, 5) - F(96, 5) * a


def test_public_information_and_ties():
    rows = [Case(str(k), F(1, 2), ZERO, Authority(F(k, 4), 1)) for k in (1, 3)]
    assert resolve(TERMS, rows).paths["force"] == F(1, 8)
    common = [replace(c, signal="u") for c in rows]
    assert resolve(TERMS, common).paths["concede"] == 1
    veto = resolve(TERMS, [Case("u", 1, ZERO, Authority(0, 1))])
    assert veto.paths["settlement"] == 1
    # Do not use the forgone value under resistance when the claimant yields.
    tie = resolve(TERMS, [Case("u", 1, Option(UNIT, 1, 92), Authority(F(1, 2), 1), 1)])
    assert tie.paths["replace"] == 1


def test_invalid_units_and_missing_states():
    for bad in (-1, 0.1, True):
        with pytest.raises(ValueError):
            Capacity(UNIT, bad, 0, 2)
        with pytest.raises(ValueError):
            Terms(1, 2, bad, 1)
    with pytest.raises(ValueError):
        Authority(1, F(7, 6))
    with pytest.raises(ValueError):
        Option(UNIT, 0, 1)
    with pytest.raises(ValueError):
        resolve(TERMS, [Case("u", F(1, 2), ZERO, Authority(1, 1))])
    with pytest.raises(ValueError):
        resolve(TERMS, [])
    malformed = json.loads((HERE / "outside-example.json").read_text())
    del malformed["states"][0]["signal"]
    with pytest.raises(ValueError):
        custom(malformed)


def test_recorded_outputs():
    jobs = experiments()
    book = {**jobs, "population": cohorts(jobs)}
    assert json.loads(json.dumps(book, default=_encode)) == json.loads(RESULT.read_text())
    assert len(jobs) == 23
    assert jobs["both"]["paths"]["replace"] == 1
    assert jobs["retry"]["paths"]["retry"] == F(3, 4)
    assert jobs["retry"]["replacement_units"] == 3
    for name in ("kit_limit", "review_limit", "eligibility_limit"):
        assert jobs[name]["paths"]["force"] == F(1, 4)


def test_factory_swaps_without_changing_the_game():
    jobs = experiments()
    for key, n in [
        ("refit", 2),
        ("twice_volunteers", 2),
        ("twice_trainers", 4),
        ("limited_input", 2),
        ("limited_input_more_trainers", 2),
    ]:
        flow = jobs[key]["states"][0]["flow"]
        assert flow["available"] == n
        assert (
            flow["whole_lots"] * 2000 + flow["incomplete_post_days"] == flow["accepted_post_days"]
        )
        assert jobs[key]["paths"]["force"] == (0 if n == 4 else F(1, 4))
    for size, early, doubled in [(1402, 4, 4), (1403, 3, 4), (2751, 2, 4), (2752, 2, 3)]:
        for name, expected in [("refit", early), ("twice_trainers", doubled)]:
            cap, _ = Factory(name, 90, size, 0, 4).run()
            assert cap.available == expected
    for day in (30, 60, 90, 180):
        cap, flow = Factory("refit", day, 2000, 2, 4).run()
        assert cap.available <= max(0, flow["whole_lots"] - 2)
    data = json.loads((HERE / "outside-example.json").read_text())
    state = data["states"][0]
    del state["shift"]
    state["factory"] = dict(plan="refit", days=90, post_days_per_lot=2000, prior=0, eligible=4)
    assert custom(data)["paths"]["force"] == F(1, 4)


def test_incompatible_capacity_is_rejected_even_across_signals():
    a = Case("one", F(1, 2), ZERO, Authority(1, 1))
    for other in (Basis("lot", 90), Basis("hour", 1)):
        b = replace(a, signal="two", option=Option(other, 0, 0))
        with pytest.raises(ValueError, match="units or deadlines"):
            resolve(TERMS, [a, b])


def test_nested_worker_and_decision():
    jobs = experiments()
    assert [jobs[tag]["paths"]["force"] for tag in ("good_exit", "poor_exit", "cannot_wait")] == [
        0,
        F(1, 4),
        0,
    ]
    assert jobs["poor_exit_with_option"]["demands"] == 0
    assert jobs["poor_exit_with_option"]["paths"]["replace"] == 1
    assert jobs["good_exit_with_option"]["paths"]["concede"] == 1
    assert jobs["cannot_wait"]["choices"]["common"]["willing"]
    assert not jobs["cannot_wait"]["choices"]["common"]["funded"]
    data = json.loads((HERE / "outside-example.json").read_text())
    data["worker"] = dict(success=100, harm=100, safe=50, funds=10, need=10)
    assert custom(data)["paths"]["concede"] == 1


def test_composition_preserves_symmetric_game_and_competing_effects():
    for j, stake, value, recourse, cost in product(
        range(5), (1, 4, 10), (0, 1, 3, 20), (0, 1), (0, 1, 4)
    ):
        t = Terms(stake, 4, 1, cost)
        state = Case("s", 1, Option(UNIT, 2, value), Authority(F(j, 4), 1), recourse)
        agent = Worker(stake, 4, 0, 0, 0)
        base = resolve(t, [state], worker=agent)
        assert base == resolve(t, [state])
        improved = resolve(t, [state], worker=replace(agent, safe=2))
        blocked = resolve(t, [state], worker=replace(agent, need=1))
        assert improved.paths["force"] <= base.paths["force"]
        assert blocked.paths["force"] == 0
        assert base.demands == (base.choices["s"].action != "decline")


def test_population_sums_only_comparable_exposures():
    jobs = experiments()
    c = cohorts(jobs)
    assert [row["expected_paths"]["force"] for row in c.values()] == [10, 20, 5, 0]
    for row in c.values():
        assert sum(row["expected_paths"].values()) == row["disputes"] == 100
    assert c["replacement"]["expected_demands"] == 60
    assert c["replacement"]["expected_paths"]["replace"] == 40
    with pytest.raises(ValueError):
        population(jobs, {"refit": 1, "poor_exit": 1})
    with pytest.raises(ValueError):
        population(jobs, {})
