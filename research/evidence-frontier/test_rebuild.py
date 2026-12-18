"""Verify from inputs alone, including when stale outputs could mask a failure."""

import json

import analyze
import pytest


@pytest.mark.parametrize("outcome", ["pass", "fail", "missing", "extra"])
def test_existing_work_survives_check(tmp_path, monkeypatch, outcome):
    source = tmp_path / "original files"
    source.mkdir()
    for name in analyze.NEEDED:
        path = source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("input")
    original = (analyze.HERE / "results.json").read_bytes()
    (source / "summary.json").write_bytes(original)
    (source / "artifacts").mkdir()
    (source / "artifacts/index.html").write_text("my report")
    calls = []

    def run(folder, *, quiet):
        assert quiet and folder != source
        calls.append(folder)
        assert not (folder / "summary.json").exists()
        assert not (folder / "artifacts/index.html").exists()
        for name in analyze.NEEDED:
            assert (folder / name).samefile(source / name)
        if outcome == "missing":
            return
        results = json.loads(original)
        if outcome == "fail":
            results.pop(next(iter(results)))
        if outcome == "extra":
            results["unexpected"] = None
        (folder / "summary.json").write_text(json.dumps(results))

    monkeypatch.setattr(analyze, "analyze", run)
    if outcome == "pass":
        analyze.rebuild(source, True)
    else:
        with pytest.raises(FileNotFoundError if outcome == "missing" else ValueError):
            analyze.rebuild(source, True)
    assert len(calls) == 1 and not calls[0].exists()
    assert (source / "summary.json").read_bytes() == original
    assert (source / "artifacts/index.html").read_text() == "my report"


def test_no_work_without_all_inputs(tmp_path, monkeypatch):
    monkeypatch.setattr(analyze, "analyze", lambda *a, **kw: pytest.fail("started early"))
    with pytest.raises(FileNotFoundError, match="Missing study inputs"):
        analyze.rebuild(tmp_path, True)
