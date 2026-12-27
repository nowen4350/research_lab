"""Test the retrospective statistic without storing any evaluation row."""

from itertools import combinations
from statistics import mean

import pytest
import sim_choice as design
from sim_replay import RESULT, decisions, sensitivity, summarize, validate

from data.evidence import read


def test_rederived_menu_means():
    cases = 0
    for n in range(1, 7):
        for seed in range(20):
            # Ties and zero scores are intentional.
            sim = [[(seed * (i + 2) + j * i) % 6 for j in range(4)] for i in range(n)]
            obs = [[10 * ((i + seed + j * i) % 11) for j in range(4)] for i in range(n)]
            ballot = {"inputs": sim, "choices": design.ballots(sim)}
            rows, curve = decisions(ballot, obs)
            for width, observed in enumerate(curve, 1):
                checked = []
                for cols in combinations(range(n), width):
                    for task in range(4):
                        i = max(cols, key=lambda c: sim[c][task])
                        checked.append(obs[i][task])
                    cases += 1
                assert observed == pytest.approx(mean(checked) / 10)
            summary = summarize(rows)
            assert curve[-1] == pytest.approx(summary["selected"])
            assert curve[0] == pytest.approx(summary["uniform"])
            assert summary["selected"] <= summary["two"] <= summary["upper"]
    assert cases == 2400


def test_error_budget_only_for_changed_choices():
    rows = [[20, 20, 20, 20], [10, 10, 10, 40]]
    proposals = {"inputs": rows, "choices": design.ballots(rows)}
    out = sensitivity(proposals, rows)
    assert out["different_choices"] == 1
    assert out["sufficient_error_limit_pp"] == 1
    assert out["task_gains_pp"] == [0, 0, 0, 2]
    assert out["tied_decisions"] == 0
    worst = [[20, 20, 20, 30], [10, 10, 10, 30]]
    assert summarize(decisions(proposals, worst)[0])["selected_minus_fixed_pp"] == 0
    assert design.predict([[0] * 4] * 2, [1, 0])["single"] == 0


def test_bad_inputs_and_changed_pdf(tmp_path):
    for line in ("Wrong 0.100", "Name 0.0002", "Name 1.200"):
        with pytest.raises(ValueError):
            design.parse([line], 0, ["Name"], 1, (0,))
    with pytest.raises(ValueError):
        design.predict([[1, 2]], [0])
    with pytest.raises(ValueError):
        decisions({"inputs": [[1] * 4], "choices": []}, [[0] * 4])
    pdf = tmp_path / "other.pdf"
    pdf.write_bytes(b"changed source")
    with pytest.raises(ValueError, match="Wrong paired"):
        design.table(pdf)


def test_summary_invariants_and_deletion():
    data = read(RESULT)
    validate(data)
    assert min(data["omit_one_task_pp"]) > 0
    assert data["exclude_early_checkpoint"]["selected_minus_fixed_pp"] == 8.05
    for keys in [
        ("setups", "google_visual", "by_menu_size", 0),
        ("setups", "google_variant", "sim"),
        ("omit_one_task_pp", 2),
        ("both_visual", "upper"),
        ("post_hoc", "widow_visual", "task_gains_pp", 1),
    ]:
        copy = read(RESULT)
        rec = copy
        for k in keys[:-1]:
            rec = rec[k]
        rec[keys[-1]] += 0.1
        with pytest.raises(ValueError):
            validate(copy)
