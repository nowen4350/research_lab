import copy
import json
from pathlib import Path

import dd_grid
import pytest

DATA = dd_grid.load("grid-inputs.json")
FILINGS = dd_grid.load("grid-filings.json")
RESULT = dd_grid.load("grid.json")


def test_public_replay_matches():
    assert dd_grid.analyze(DATA, FILINGS) == RESULT


def test_every_unit_is_kept_and_unfinished_ones_stay_censored():
    chain = RESULT["chain"]
    assert len(chain) == 18
    pending = {u for u, r in chain.items() if r["commercial"] is None}
    assert pending == {"CUG1", "CUG2"}
    assert all(chain[u]["days_grid_to_commercial"] is None for u in pending)
    assert all(chain[u]["censored_days"] > 0 for u in pending)
    assert all(r["days_grid_to_commercial"] > 0 for u, r in chain.items() if u not in pending)


def test_a_past_epa_date_on_a_future_unit_is_not_a_grid_date():
    planned = DATA["epa_date_passed_still_future"]
    assert set(planned) == set(RESULT["overdue_days"]) == {f"ACT{i}" for i in range(21, 27)}
    assert not set(planned) & set(RESULT["chain"])
    assert set(RESULT["overdue_days"].values()) == {404}


def test_epa_grid_dates_fall_in_the_quarters_tva_reported():
    sync = DATA["epa_first_grid_date"]
    for units, start, end in (
        (range(25, 29), "2024-10-01", "2024-12-31"),
        ((21, 22, 23, 24, 29, 30), "2025-01-01", "2025-03-31"),
    ):
        assert all(start <= sync[f"JCT{u}"] <= end for u in units)
    assert all("2023-10-01" <= sync[f"PCC{u}"] <= "2023-12-31" for u in (5, 6, 7))
    # Two units that TVA separately dates to January 2025.
    assert all(sync[f"JCT{u}"].startswith("2025-01") for u in (29, 30))


def test_blank_reports_are_not_zero_output():
    january = DATA["epa_unit_months"]["PCC5"]["2024-01"]
    assert january == {"mwh": 0.0, "days": 0, "blank_days": 31}
    changed = copy.deepcopy(DATA)
    changed["epa_unit_months"]["PCC5"]["2024-06"]["blank_days"] = 1
    with pytest.raises(ValueError, match="Incomplete first year for Paradise"):
        dd_grid.analyze(changed, FILINGS)
    assert RESULT["area_increments"][1]["new_unit_gross_change_twh"]["Johnsonville"] is None


def test_energy_needs_dates_and_loading():
    start = dd_grid.day("2025-01-16")
    assert dd_grid.predicted([start], 1.0, ["2024-12", "2025-01"], 10) == pytest.approx(3.84)
    assert dd_grid.predicted([start], 0.5, ["2025-02"], 10) == pytest.approx(3.36)
    assert dd_grid.predicted([None], 1.0, ["2025-02"], 10) == 0
    scores = RESULT["johnsonville_calendars"]["scores"]
    # Perfect dates still miss the energy. This is the central negative result.
    assert scores["actual_commercial"]["mean_absolute_date_error_days"] == 0
    misses = scores["actual_commercial"]["peer_model_minus_total_gwh"]
    assert all(v < -200 for v in misses.values())
    assert misses["epa_only"] > misses["tva_unit_read_as_gwh"]


def test_unit_reading_changes_the_total_and_literal_reading_contradicts_epa():
    totals = RESULT["johnsonville_calendars"]["output_gwh"]
    assert totals["epa_only"] < totals["tva_unit_as_printed"] < totals["epa_only"] + 0.1
    printed = FILINGS["test_energy_printed"]["johnsonville_by_quarter"]
    assert sum(printed.values()) == 99
    overlap = RESULT["johnsonville_calendars"]["unit_26_epa_before_commercial_gwh"]
    assert totals["tva_unit_read_as_gwh"] == pytest.approx(
        totals["epa_only"] + 99 - overlap, abs=0.002
    )
    # One unit in one quarter already exceeds the literal total for all ten units.
    assert overlap > 50 * sum(printed.values()) / 1000
    assert overlap == pytest.approx(printed["2025-07"], abs=0.5)


def test_cumberland_output_is_absent_from_both_agencies():
    assert not any(u.startswith("CUG") for u in DATA["epa_unit_months"])
    assert DATA["eia923_cumberland_2026"]
    assert all(row.startswith("ST ") for row in DATA["eia923_cumberland_2026"])


def test_supply_rows_add_up():
    for row in FILINGS["supply_million_kwh"].values():
        assert sum(v for k, v in row.items() if k != "total") == row["total"]


def test_peak_share_uses_the_same_hours():
    for year, lines in DATA["peak_hours"].items():
        assert len(lines) == len({x["hour_cst"] for x in lines}) == dd_grid.PEAKS
        assert all(x["hour_cst"].startswith(year) for x in lines)
        for name in dd_grid.NEW:
            summary = RESULT["peak_hours"][year][name]
            unknown = (
                summary["unknown_before_first_service"] + summary["unknown_after_first_service"]
            )
            assert summary["observed_hours"] + unknown == dd_grid.PEAKS
            if not summary["observed_hours"]:
                assert "mean_pct" not in summary
                continue
            low, high = summary["all_hours_pct_bounds"]
            assert low <= summary["mean_pct"] and (unknown == 0) == (low == high)
            shifted = summary["mean_pct_unit_clock_shifted"]
            assert shifted["0"] == summary["mean_pct"]
            assert max(abs(v - shifted["0"]) for v in shifted.values()) < 3


def test_two_agencies_agree_on_scale_of_test_energy():
    row = RESULT["johnsonville_test_energy_gwh"]
    printed = sum(row["tva_by_quarter_as_printed"].values())
    assert all(0.8 < x / printed < 1.25 for x in row["estimate"].values())
    assert row["single_month_baseline_bounds"][0] > 10
    assert 0.95 < RESULT["eia_epa_paradise"]["ratio"] < 1


def write_inputs(root):
    (root / "units-daily.csv").write_text(
        "plant,unit,date,hours,gross_mwh\n1,PCC5,2024-01-01,0,\n1,PCC5,2024-01-01,2,8\n"
    )


def test_duplicate_unit_days_fail(tmp_path):
    write_inputs(tmp_path)
    with pytest.raises(ValueError, match="Duplicate unit day"):
        dd_grid.extract(tmp_path)


def test_changed_bytes_fail(tmp_path):
    (tmp_path / "x.csv").write_text("a\n")
    manifest = {"extracts": {"x.csv": {"bytes": 2, "sha256": "0" * 64}}, "documents": {}}
    with pytest.raises(ValueError, match="Changed input"):
        dd_grid.verify(tmp_path, manifest)


def test_manifest_covers_the_filings():
    files = json.loads((Path(dd_grid.__file__).parent / "grid-files.json").read_text())
    assert len(files["documents"]) == 14
    assert all(r["checks"] and r["url"].startswith("https://") for r in files["documents"].values())
    assert set(files["recipes"]) == set(files["extracts"]) and len(files["extracts"]) == 7
    used = {name for recipe in files["recipes"].values() for name in recipe["from"]}
    assert used == set(files["upstream"]) and len(used) == 38


def test_area_hours_move_from_utc_end_to_central_start(tmp_path):
    fields = ["Balancing Authority", "UTC Time at End of Hour", *dd_grid.AREA_FIELDS.values()]
    path = tmp_path / "area.csv"
    path.write_text(
        ",".join(fields)
        + '\nTVA,1/22/2025 2:00:00 PM,"35,086","35,086",1,"-5,917",2'
        + "\nPJM,1/22/2025 2:00:00 PM,1,1,1,1,1\n"
    )
    assert dd_grid.area_rows(path) == [("2025-01-22T07", "35086", "35086", "1", "-5917", "2")]


def test_build_refuses_changed_sources(tmp_path, monkeypatch):
    (tmp_path / "facility-2026.csv").write_text("changed")
    record = {"upstream": {"facility-2026.csv": {"bytes": 7, "sha256": "0" * 64}}}
    monkeypatch.setattr(dd_grid, "load", lambda _: record)
    with pytest.raises(ValueError, match="Changed input"):
        dd_grid.build(tmp_path, tmp_path / "out")
    assert not (tmp_path / "out").exists()
