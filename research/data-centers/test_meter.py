from copy import deepcopy

import pytest
from ledger import read
from meter import METHODS, TARGETS, backtest, evaluate, history, intensity, mae, predict, split

REPORTS = read("utility-results.json")["reports"]["novec_july"]


def test_methods_on_a_hand_worked_series():
    forecasts = {k: f([100, 110, 150, 200]) for k, f in METHODS.items()}
    assert forecasts == pytest.approx(
        {
            "no_change": 200,
            "last_increase": 250,
            "last_growth": 200 * 200 / 150,
            "three_year_increase": 200 + 100 / 3,
            "three_year_growth": 200 * 2 ** (1 / 3),
        }
    )


@pytest.mark.parametrize("vintage", [2023, 2024, 2025, 2026])
def test_forecasts_ignore_projections_and_every_other_report(vintage):
    changed = deepcopy(REPORTS)
    for edition, metrics in changed.items():
        for row in metrics.values():
            for year in row:
                if edition != str(vintage) or int(year) > vintage:
                    row[year] = -1e9
    assert predict(changed, vintage) == predict(REPORTS, vintage)
    changed = deepcopy(REPORTS)
    changed[str(vintage)]["coincident_mw"][str(vintage)] += 1
    assert predict(changed, vintage) != predict(REPORTS, vintage)


def test_original_history_and_first_actual_survive_later_revisions():
    assert history(REPORTS, 2025) == [545, 808, 1050, 1387]
    assert history(REPORTS, 2026) == [806, 1048, 1384, 1850]
    first, later = backtest(REPORTS), backtest(REPORTS, 2026)
    assert [first[t]["actual"] for t in TARGETS] == [1049, 1387, 1850]
    assert [later[t]["actual"] for t in TARGETS] == [1048, 1384, 1850]
    changed = deepcopy(REPORTS)
    for year in ("2024", "2025"):
        changed["2026"]["coincident_mw"][year] += 500
    assert backtest(changed) == first
    assert backtest(changed, 2026) != later


def test_projection_cannot_be_scored_as_an_actual():
    with pytest.raises(ValueError):
        backtest(REPORTS, 2025)
    with pytest.raises(ValueError):
        intensity(REPORTS, 2027, 2026)


def test_scores_match_the_published_comparison_and_lock():
    published = read("utility-results.json")
    score = mae(backtest(REPORTS))
    old = published["novec_mean_absolute_error_mw"]
    assert score["utility"] == old["forecast"]
    assert score["last_increase"] == pytest.approx(old["previous_change_baseline"], abs=0.001)
    lock = read("targets-lock.json")["novec_peak_mw"]
    result = evaluate(REPORTS)
    assert result["july_2027_mw"]["last_increase"] == lock["previous_change_baseline"]
    assert result["july_2027_utility_mw"] == lock["latest"]


def test_center_split_adds_up_and_isolates_each_factor():
    assert split(10, 100, 12, 120)["mw_per_center_mw"] == pytest.approx(0)
    assert split(10, 100, 10, 130)["centers_mw"] == 0
    for t in TARGETS:
        for edition in (t, 2026):
            row = intensity(REPORTS, t, edition)["actual_minus_utility"]
            low, high = row["centers_mw_by_order"]
            assert row["centers_mw"] + row["mw_per_center_mw"] == pytest.approx(row["total_mw"])
            assert low <= row["centers_mw"] <= high


def test_saved_results_replay():
    assert evaluate(REPORTS) == read("meter-results.json")
