"""Public-only gates and failure cases for the submission archive."""

import json
from pathlib import Path

import pytest
import retaliation_replay as replay
from retaliation_data import PRIVATE
from retaliation_verify import flows, paired, quick, rankings


def test_offline_without_inputs(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert not PRIVATE.exists()
    replay.run()
    assert not PRIVATE.exists()
    spec = replay.specification()
    assert len(spec["files"]) == len(set(spec["files"])) == 171
    assert all(Path(k).parts[0] in ("tariff-test", "retaliation-transfer") for k in spec["files"])
    assert sum(k.startswith("tariff-test/v1/") for k in spec["files"]) == 14
    assert sum(k.startswith("retaliation-transfer/v1/flows/") for k in spec["files"]) == 105


def test_invalid_input_names(monkeypatch, tmp_path):
    d = json.loads(replay.IMPORTS.read_bytes())
    f = tmp_path / "wrong.json"
    monkeypatch.setattr(replay, "IMPORTS", f)
    bad = d["documents"].pop(next(iter(d["documents"])))
    f.write_text(json.dumps(d))
    with pytest.raises(ValueError, match="count"):
        replay.specification()
    d["documents"]["../escape.json"] = bad
    f.write_text(json.dumps(d))
    with pytest.raises(ValueError, match="Unsafe"):
        replay.specification()


def test_subset_checks_reject_incoherent_results():
    data = quick()
    changed = data["choice"]
    changed["composition"]["2023"]["canada"]["sales"]["gain"] = 0.04
    with pytest.raises(ValueError, match="Gain"):
        rankings(changed, data["falsifiers"])
    with pytest.raises(ValueError, match="changed"):
        replay.confirm("choice", changed)
    with pytest.raises(ValueError, match="Unknown"):
        replay.confirm("../inputs", {})
    erased = data["mirror"]
    erased["inputs"]["releases"] = {}
    with pytest.raises(ValueError, match="export"):
        flows(data["impact"], erased)
    sample = data["impact"]["observed"]["annual"]["cn"]["test"]
    sample["target"]["full"] = sample["target"]["loss"] + 1
    with pytest.raises(ValueError, match="Unnested"):
        paired(sample)


def test_nonempty_evidence_and_no_rows():
    out = quick()
    assert set(out["impact"]["timing"]["main"]["fixed"]) == {"early", "during", "late"}
    assert out["impact"]["audit"]["outcomes"]["pairs_checked"] == 860

    def inspect(value):
        if isinstance(value, dict):
            assert not {"hs", "cmdCode", "partnerCode", "naics", "district", "close_gop"} & set(
                value
            )
            for v in value.values():
                inspect(v)
        elif isinstance(value, list):
            for v in value:
                inspect(v)

    inspect(out)
