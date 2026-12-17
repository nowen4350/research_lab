"""Model checks, including independent numerical and input-integrity tests."""

from collections import Counter
from dataclasses import replace
from math import exp, log, sqrt
from statistics import NormalDist, mean

import borrowing
import full_text
import pytest
from decision import study_value

import frontier


def test_sample_value_matches_quantile_integration():
    prior, sd, se, burden = 1.5, 1.5, 2.7 / 3.92, 2.0
    result = study_value(prior, sd, se, burden, 2.5)
    sampling = NormalDist(prior, sqrt(sd**2 + se**2))

    def payoff(estimate):
        result = study_value(prior, sd, se, burden, estimate)
        return max(result["post_mean"] - burden, 0)

    numeric = mean(payoff(sampling.inv_cdf((i + 0.5) / 5000)) for i in range(5000))
    assert result["evsi"] == pytest.approx(numeric, abs=0.0001)
    assert result["switch"] and result["conditional_gain"] == pytest.approx(0.3258664)
    assert study_value(prior, sd, se, 0.5, 2.5)["conditional_gain"] == 0


def test_expected_study_value_does_not_peek_at_result():
    for center in (-2, 0, 1, 4):
        for burden in (0, 1, 2, 3, 4, 5):
            base = study_value(center, 1, 1, burden, 4)
            assert base["evsi"] == study_value(center, 1, 1, burden, -4)["evsi"]
            assert 0 <= base["evsi"] <= NormalDist().pdf(0)
            assert base["evsi"] >= study_value(center, 1, 3, burden, 4)["evsi"] - 1e-12
    with pytest.raises(ValueError):
        study_value(1, 0, 0.5, 1, 2)


def test_borrowing_fixed_effect_reduces_to_precision_weighting():
    rows = borrowing.studies()
    assert len(rows) == 6 and sum(x.group for x in rows) == 3
    assert exp(rows[2].y) == pytest.approx(1 / 2.02)
    target = rows[-1]
    var = 1 / (1 / 0.7**2 + sum(1 / x.se**2 for x in rows[:-1]))
    mu = var * sum(x.y / x.se**2 for x in rows[:-1])
    _, dist = borrowing.component(rows[:-1], target, 1, 0.7, 0)
    assert dist.mean == pytest.approx(mu)
    assert dist.variance == pytest.approx(var + target.se**2)
    with pytest.raises(ValueError, match="target"):
        borrowing.predictive(rows, target, "separate")


def test_borrowing_no_leakage_and_quadrature_stability():
    rows = borrowing.studies()
    point = rows[-1]
    altered = replace(point, y=log(2))
    for mode in borrowing.MODES:
        guess = borrowing.predictive(rows[:-1], point, mode)
        repeat = borrowing.predictive(rows[:-1], altered, mode, steps=480)
        assert sum(w for w, _ in guess) == pytest.approx(1.0)
        for p in (0.025, 0.5, 0.975):
            assert borrowing.quantile(guess, p) == pytest.approx(
                borrowing.quantile(repeat, p), abs=1e-6
            )
    common = borrowing.predictive(rows[:-1], point, "common")
    partial = borrowing.predictive(rows[:-1], point, "partial")
    assert borrowing.quantile(common, 0.975) < point.y < borrowing.quantile(partial, 0.975)


def test_related_group_only_affects_models_that_share():
    small = borrowing.Estimate(1, 0, -1, 0.2)
    large = replace(small, y=1)
    future = borrowing.Estimate(2, 1, 0, 0.2)
    for mode in borrowing.MODES:
        a, b = [
            borrowing.quantile(borrowing.predictive([row], future, mode), 0.5)
            for row in (small, large)
        ]
        if mode in ("separate", "independent"):
            assert a == b
        else:
            assert a < 0 < b


def test_projection_uses_only_prior_data_and_compares_equal_origins():
    totals = dict.fromkeys(range(1980, 2026), 1000000)
    history = {
        (group, year): Counter(rct=year - 1978) for group in frontier.SUBJECTS for year in totals
    }
    origins = []
    for h in frontier.HORIZONS:
        metrics = frontier.stress_test(totals, history, h, matched=True)
        origins.append((metrics["first"], metrics["last"]))
        assert metrics["linear"]["mae"] == 0
        assert metrics["flat"]["mae"] == h + 1
        assert metrics["comparisons"] == 33
    assert set(origins) == {(1994, 2004)}
    initial = frontier.projection(totals, history, "breast", 2000, 6)
    history["breast", 2006]["rct"] = 10000
    assert frontier.projection(totals, history, "breast", 2000, 6) == initial
    with pytest.raises(ValueError, match="No usable"):
        frontier.stress_test(totals, history, 60)


def test_location_label_handles_mixed_and_invalid_spans():
    files = {
        "README.md": "# Caveat: Incorrect 102",
        full_text.ANNOTATIONS: (
            "PromptID,PMCID,Valid Label,Valid Reasoning,In Abstract\n"
            "101,2,True,True,False\n101,2,True,True,True\n102,3,True,True,True\n"
            "103,4,True,False,False\n104,5,True,True,False\n104,5,True,True,False\n"
        ),
    }
    labels, counts = full_text.accepted(files, {x: {"PMCID": str(x - 99)} for x in range(101, 105)})
    assert set(labels) == {101, 104}
    assert any(labels[101]) and not any(labels[104])
    assert counts["mixed_locations"] == 1 and counts["retained_annotations"] == 4
    files = {f"splits/{name}_article_ids.txt": "1\n" for name in full_text.SPLITS}
    with pytest.raises(ValueError, match="leaks"):
        full_text.splits(files)


def test_full_text_priority_independent_of_hidden_outcome():
    group = [
        full_text.Assignment(str(i), bytes([i]), (float(i % 2), 0.5, 0.5), i % 2 == 0)
        for i in range(40)
    ]
    predict = full_text.estimate(group[:20])
    test = group[20:]
    for row in test:
        assert predict(row) == predict(replace(row, beyond=not row.beyond))
    assert full_text.allocation(test, predict)["25"] == {
        "open": 5,
        "random_expectation": 2.5,
        "fitted": 5,
        "low_overlap": 5,
    }
    effect = full_text.robustness(test, predict, 40)
    assert min(effect["low_minus_random"]) > 0
    assert effect["low_minus_fitted"] == [0, 0]
    assert full_text.overlap("blood pressure", {"pressure"}) == 0.5
