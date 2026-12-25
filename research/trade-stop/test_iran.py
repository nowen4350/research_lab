import hashlib
import json
import os
from pathlib import Path

import iran
import pytest
from openpyxl import Workbook

RESULT = json.loads((iran.HERE / "iran.json").read_text())


def test_bridge_closes_and_keeps_signs():
    row = iran.bridge(108.0, 97.0, 104.0, 100.0, 13.0)
    assert row["supply_gap"] == 11
    assert row["elsewhere"] == 2
    assert row["lower_use"] + row["planned_build"] + row["actual_draw"] == row["supply_gap"]
    assert row["closure"] == 0


def test_a_build_is_a_negative_draw():
    row = iran.bridge(108.0, 106.0, 104.0, 103.0, 2.0)
    assert row["actual_draw"] == -3
    assert row["closure"] == 0


def test_barrels_use_calendar_days():
    flow = {(2024, 2): 1.0, (2026, 2): 1.0, (2026, 3): 2.0}
    assert iran.total(flow, [(2024, 2)]) == 29
    assert iran.total(flow, [(2026, 2), (2026, 3)]) == 90
    assert iran.mean(flow, [(2026, 2), (2026, 3)]) == pytest.approx(90 / 59)
    assert iran.previous((2026, 1)) == (2025, 12)


def test_a_statistical_revision_is_not_a_response():
    months = [(2026, 3)]
    old = {(2025, 3): 100.0, (2026, 3): 101.0}
    new = {(2025, 3): 103.0, (2026, 3): 104.0}
    plan = iran.expected(old, new, months)
    assert plan[2026, 3] - new[2026, 3] == 0
    assert iran.expected(old, new, months, "year_ago")[2026, 3] == 103
    with pytest.raises(ValueError):
        iran.expected(old, new, months, "guess")


def series(**levels):
    before, after = (2026, 3), (2026, 4)
    return {k: {before: a, after: b} for k, (a, b) in levels.items()}


def test_counted_stocks_leave_only_the_rest_to_balance():
    steo = series(
        pasxpus=(1300, 1270),
        cosqpus=(400, 370),
        pasc_ooecd_t3=(1500, 1560),
        patc_world=(100, 100),
        papr_world=(99, 97),
    )
    row = iran.draws(steo, [(2026, 4)])[2026, 4]
    assert row["us_commercial"] == row["us_reserve"] == 1
    assert row["other_oecd_commercial"] == -2
    assert row["balancing_item"] == 3
    assert row["total"] == 3


def test_reader_skips_unpublished_months(tmp_path):
    book = Workbook()
    book.remove(book.active)
    for name in iran.TABLES:
        sheet = book.create_sheet(name)
        for _ in range(2):
            sheet.append(["note"])
        sheet.append([None, None, 2026])
        sheet.append([None, None, "Jan"])
        sheet.append(["PAPR_X", "X", 1.5, "-  ", 2.5])
    path = tmp_path / "steo.xlsx"
    book.save(path)
    assert iran.read_steo(path) == {"papr_x": {(2026, 1): 1.5, (2026, 3): 2.5}}


def test_transcribed_numbers_need_their_sentence(tmp_path):
    (tmp_path / "page.html").write_text("<p>Stocks fell by <b>10</b> mb.</p>")
    claim = {
        "file": "page.html",
        "value": 10,
        "offset": 7,
        "characters": 13,
        "sha256": hashlib.sha256(b"fell by 10 mb").hexdigest(),
    }
    assert iran.read_claims({"claims": {"draw": claim}}, tmp_path) == {"draw": 10}
    with pytest.raises(ValueError):
        iran.read_claims({"claims": {"draw": claim | {"offset": 8}}}, tmp_path)


def test_changed_input_is_rejected(tmp_path):
    (tmp_path / "a").write_text("changed")
    with pytest.raises(ValueError):
        iran.verify({"files": [{"file": "a", "sha256": "0" * 64}]}, tmp_path)


def test_result_is_consistent_in_barrels():
    months = RESULT["monthly"]
    assert len(months) == 9
    assert RESULT["coverage"]["days"] == 275
    for row in months.values():
        parts = row["lower_use"] + row["planned_build"] + row["actual_draw"]
        assert parts == pytest.approx(row["supply_gap"], abs=0.003)
        assert row["gulf_loss"] - row["elsewhere"] == pytest.approx(row["supply_gap"], abs=0.003)
        stocks = row["stocks"]
        named = sum(v for k, v in stocks.items() if k != "total")
        assert named == pytest.approx(row["actual_draw"], abs=0.003)
    barrels = RESULT["stock_draw_mb"]
    assert barrels["total"] == pytest.approx(RESULT["nine_months_mb"]["actual_draw"], abs=0.01)


def test_result_reports_the_checks_that_can_fail():
    assert max(RESULT["eia_published_row_max_difference"].values()) < 0.01
    checks = RESULT["observed_stock_check_mb"].values()
    assert len(checks) == 5
    for check in checks:
        gap = check["eia_implied_draw"] - check["iea_observed_draw"]
        assert gap == pytest.approx(check["difference"], abs=0.002)
        assert (check["provisional_50mb"] == "pass") == (abs(gap) <= 50)
    failed = [
        k for k, r in RESULT["observed_stock_check_mb"].items() if r["provisional_50mb"] == "fail"
    ]
    assert failed == ["2026-09"]
    deltas = RESULT["named_outside"]
    assert deltas["net"] + deltas["unallocated"] == pytest.approx(
        RESULT["nine_months"]["elsewhere"], abs=0.002
    )
    labels = RESULT["security_page_supply_row_max_error"]
    assert labels["one_quarter_later"] < 0.1 < labels["as_labelled"]
    for year in RESULT["china_april_to_september"].values():
        assert abs(year["production_plus_net_imports_less_runs"]) < 0.01


@pytest.mark.skipif("IRAN_INPUT" not in os.environ, reason="private inputs not selected")
def test_offline_rebuild_matches():
    assert iran.build(Path(os.environ["IRAN_INPUT"])) == RESULT
