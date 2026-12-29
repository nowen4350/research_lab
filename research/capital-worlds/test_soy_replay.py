"""Public anchors, package integrity and fail-closed replay paths."""

from shutil import copyfile

import pytest
from soy_inputs import HERE, compare
from soy_replay import GROUPS, documents, public, run


def test_public_snapshot_and_disagreement():
    d = public()
    assert len(d) == len(GROUPS) == 8 and len(documents()) == 234
    assert d["annual"]["listed_only"]["us"] == -5333109
    assert d["annual"]["episodes"]["2018"]["receipts"]["full"] is False
    assert d["arrival"]["launch"]["180d"]["filled"] == [0, 4356315]
    assert d["arrival"]["month_end"]["09"][2] == 257428
    assert d["arrival"]["month_end"]["10"][1] == -262459
    assert d["shipping"]["periods"]["2025-09-08"]["FAS"][:2] == [-10189204, 1089805]
    assert d["customs"]["shipment_compatibility"]["unmatched"]["0-120"] == [2544737, 0]
    assert "0-60" in d["transit"]["MDIC"]["jointly_feasible"]
    assert d["buyers"]["pairs"]["buyers"] == 7
    assert d["receivers"]["measured_all"]["unmatched_shift_0_to_3"][:2] == [[1, 164148], [0, 0]]
    b = d["balance"]["Brazil"]
    assert b["same_year_received"]["CONAB_monitor"][1] == 1605668
    assert b["LSPA_survey_scenario"]["at_minimum_2025_landed_change_low"] < 0


def test_quick_audit_never_claims_a_replay(tmp_path, capsys):
    run()
    assert "No source data read" in capsys.readouterr().out
    with pytest.raises(FileNotFoundError):
        run(tmp_path)
    assert "byte-exact" not in capsys.readouterr().out


def test_missing_changed_and_stale_aggregates(tmp_path):
    with pytest.raises(FileNotFoundError):
        public(tmp_path)
    for f in HERE.glob("soy-*.json"):
        copyfile(f, tmp_path / f.name)
    d = public(tmp_path)
    (tmp_path / "soy-customs.json").write_text("{}")
    with pytest.raises(ValueError, match="bytes"):
        public(tmp_path)
    with pytest.raises(ValueError, match="Changed"):
        compare("buyers", d["annual"])
