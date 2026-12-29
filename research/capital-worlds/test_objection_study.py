"""Fast public self-checks and failure paths. No scientific packages required."""

import json
import subprocess
import sys

import objection_release as release
import objection_study as study
import pytest
from objection_results import canonical
from objection_sources import caster_rows, require


def test_ordinary_artifacts_and_dependency_boundary():
    study.check()
    cmd = (
        "import sys,objection_study as s; s.check(); "
        "assert all(p not in sys.modules for p in ('numpy','scipy','openpyxl','pypdf'))"
    )
    subprocess.run([sys.executable, "-c", cmd], check=True, cwd=release.HERE)


def test_pin_and_forecast_fail_closed(tmp_path, monkeypatch):
    assert len(release.pins()) == 90
    docs = release.index()
    pin = next(iter(docs))
    monkeypatch.setattr(release, "index", lambda: docs)
    wrong = tmp_path / pin
    wrong.parent.mkdir(parents=True)
    wrong.write_bytes(b"wrong source")
    with pytest.raises(ValueError, match="Archive"):
        release.verify_inputs(tmp_path)
    docs.pop(pin)
    with pytest.raises(ValueError, match="input"):
        release.pins()
    monkeypatch.setattr(release, "LOCKS", {"": "0" * 64})
    with pytest.raises(ValueError, match="prediction"):
        release.check_locks()


def test_corrupt_aggregate_rejected():
    data = json.loads(release.artifact("accounting").read_text())
    data["ledger"]["request_day_through_nov1"]["dispositions"]["outcomes"]["pending"]["kg"] += 1
    with pytest.raises(ValueError):
        study.accounting(data)
    with pytest.raises(ValueError, match="Nonfinite"):
        canonical([1, float("nan")])


def test_document_landmarks():
    require("APPX   56\nof something", ["56 of"], "test")
    with pytest.raises(ValueError, match="anchor"):
        require("rounded 5.3 million", ["53 million"], "test")
    with pytest.raises(ValueError, match="caster"):
        caster_rows("Gary Works 230 x 914–2006 straight 200 1742")


def test_restart_days_and_critical_lag():
    from datetime import date

    from objection_restart import FACTOR, START, pieces, profile, ranges, regional

    edges = [date(2020, 1, 1), START, date(2020, 7, 1), date(2021, 1, 1)]
    assert pieces(*edges) == (0, 91)
    assert pieces(edges[1], edges[3], edges[0], edges[2]) == (91, 184)
    assert regional(START, edges[3]) / FACTOR == pytest.approx(3800 * 275 / 366)
    assert regional(START, edges[3], 275) == regional(START, edges[3], None) == 0
    with pytest.raises(ValueError, match="Negative"):
        regional(START, edges[3], -1)
    assert ranges(edges[:2]) == [["2020-01-01"] * 2, ["2020-04-01"] * 2]
    assert all(j == 0 and not i for s, j, i, c in profile(2020, START, edges[3]) if s == "lakes")
    assert not any(s == "lakes" for s, j, i, c in profile(2021, START, edges[3]))
    t = json.loads(release.artifact("restart").read_text())
    study.restart(t)
    t["years"]["idle"]["selected_t"]["2020-04-01"][0] += 1
    with pytest.raises(ValueError):
        study.restart(t)


def test_bounds_without_case_independence():
    from objection_tail import block_zero, upper_tail

    assert upper_tail([0.7, 0.1, 0.1], 2) == pytest.approx(0.2)
    assert upper_tail([1.0, 0.0], 2) == 0
    assert upper_tail([0.0, 0.0], 0) == 1
    assert upper_tail([0.2, 0.8], 3) == 0
    assert block_zero("aba", [0.6, 0.7, 0.8]) == [2, 0.06]
    assert block_zero("aaa", [0.6, 0.7, 0.8]) == [1, 0.2]
    with pytest.raises(ValueError, match="Invalid count"):
        upper_tail([1.0, float("nan")], 1)
    with pytest.raises(ValueError, match="Invalid event"):
        block_zero(["x"], [-1])
