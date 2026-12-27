from fractions import Fraction as F
from itertools import combinations_with_replacement, product

import pytest
from taskinputs import LEDGER, RECORD, counterexample, extract, matched, per_pass, read, report

from research.continuity.coding import Issue


def test_public_replay_and_review_reversal():
    record = read(RECORD)
    assert record == report(record["inputs"])
    logging = record["logging_change"]
    assert logging["range_only"]["saved_min"] == [11.4199, 30.6966]
    lo, hi = logging["if_mean_covers_all_starters"]["saved_min"]
    assert (lo, hi) == (11.6146, 24.7195)
    # Incremental review minutes per pass. Twelve permits either sign.
    assert 0 < lo < 12 < hi < 25
    assert record["inputs"]["early.csv"]["retained"] == [60, 71]
    assert record["counterexample"]["total_min"] == [56.2022, 58.2116]


def test_rejected_work_is_still_charged():
    case = read(RECORD)["logging_change"]["if_mean_covers_all_starters"]
    gate = case["if_all_control_passes_survive_review"]
    assert gate["max_ai_passes_retained_for_definite_loss"] == 37
    assert gate["min_ai_passes_retained_for_definite_saving"] == 43
    low, high = case["with_ai_min"]
    control_low, control_high = case["without_ai_min"]
    assert low * 47 / 37 > control_high > low * 47 / 38
    assert high * 47 / 42 > control_low > high * 47 / 43
    # At equal minutes for the sole pass in each arm neither strict sign holds.
    tied = per_pass([(3, 3), (3, 3)], [1, 1])
    assert set(tied["if_all_control_passes_survive_review"].values()) == {None}


def test_bounds_against_enumerated_totals():
    intervals = list(combinations_with_replacement(range(1, 5), 2))
    sums = list(combinations_with_replacement(range(2, 9), 2))
    for (a, b), (c, d), pool in product(intervals, intervals, sums):
        feasible = [
            (x, y / 2)
            for x, y in product(range(a, b + 1), range(c, d + 1))
            if pool[0] <= x + y <= pool[1]
        ]
        totals = [(a, b), (c, d)]
        if not feasible:
            with pytest.raises(ValueError, match="Infeasible"):
                per_pass(totals, [1, 2], pool)
            continue
        result = per_pass(totals, [1, 2], pool)
        gaps = [x - y for x, y in feasible]
        ratios = [y / x for x, y in feasible]
        assert result["saved_min"] == [min(gaps), max(gaps)]
        lo, hi = result["with_over_without"]
        assert lo <= min(ratios) < lo + 0.0001
        assert hi - 0.0001 < max(ratios) <= hi


def test_noncompletion_can_erase_copilot_gap():
    http = read(RECORD)["http_server"]
    assert http["confirmed_users_among_ai_passes"] == [30, 35]
    control, ai = http["pass_mean_min"]
    tie = http["ai_nonpass_mean_min_at_tie_if_control_nonpasses_cost_zero"]
    assert ai + tie * 10 / 35 == pytest.approx(control)
    assert ai < control < ai + 315 * 10 / 35
    with pytest.raises(ValueError, match="no passes"):
        per_pass([(1, 2), (1, 3)], [0, 1])


def issue(dev, allowed, initial, revision=0, size=60):
    return Issue(dev, allowed, "complete", F(size), F(initial), revision, True, None)


def test_same_developer_and_forecast_before_weighting():
    result = matched(
        [
            issue("a", False, 60),
            issue("a", True, 30, 40),
            issue("a", True, 50, 20),
            issue("b", False, 120, size=120),
            issue("b", True, 120, size=120),
            issue("a", True, 900, size=120),
            issue("b", False, 900),
            issue("b", True, 900, None, size=120),
        ]
    )
    assert result["retained"] == [2, 3]
    assert result["forecast_min_per_arm"] == 180
    assert result["omit_one_developer_ai_minus_control_min_per_60"] == [0, 10]
    rates = counterexample(result)
    assert rates["initial_min"] == [60, 53.3333]
    assert rates["total_min"] == [60, 63.3333]
    with pytest.raises(ValueError, match="No comparable"):
        matched([issue("a", True, 30), issue("b", False, 10)])


def test_reject_changed_source(tmp_path):
    ledger = read(LEDGER)
    folder = tmp_path / ledger["directory"]
    folder.mkdir(parents=True)
    name, entry = next(iter(ledger["documents"].items()))
    (folder / name).write_bytes(bytes(entry["bytes"]))
    with pytest.raises(ValueError, match="Changed input"):
        extract(tmp_path, ledger)
